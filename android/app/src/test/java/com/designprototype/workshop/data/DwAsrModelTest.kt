package com.designprototype.workshop.data

import java.io.File
import java.nio.file.Files
import java.util.zip.GZIPOutputStream
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAsrModelTest {

    @Test
    fun aModelFileCannotBePinnedWithoutARealDigestARealSizeAndABareName() {
        val digest = "e7c4e54ee4c4c47829cc6667d5d00ed8ea7bef1dcfeef0fce766f77752a2726c"

        listOf("", "abc", digest.dropLast(1), digest + "0").forEach { bad ->
            runCatching { DwAsrModelFile("model.int8.onnx", bad, 1L) }
                .onSuccess { throw AssertionError("“$bad” was accepted as a SHA-256 and is not one.") }
        }
        runCatching { DwAsrModelFile("../databases/workshop.db", digest, 1L) }
            .onSuccess { throw AssertionError("A path was accepted where a bare file name is required.") }
        runCatching { DwAsrModelFile("model.int8.onnx", digest, 0L) }
            .onSuccess { throw AssertionError("A zero size was accepted; the storage gate reads it.") }

        runCatching {
            DwAsrModel(
                modelId = "x",
                quantisation = "int8",
                family = DwAsrModelFamily.OMNILINGUAL_ASR_CTC,
                files = listOf(
                    DwAsrModelFile("model.int8.onnx", digest, 1L),
                    DwAsrModelFile("tokens.txt", digest, 1L),
                    DwAsrModelFile("tokens.txt", digest, 1L),
                ),
                heads = listOf(DwAsrModelHead(null, "model.int8.onnx", "tokens.txt")),
                upstreamVersion = "x",
                provenance = "x",
                languageNote = "x",
            )
        }.onSuccess { throw AssertionError("Two files with one name were accepted.") }
    }

    @Test
    fun aHeadCannotOpenAFileTheModelDidNotPin() {
        val digest = "e7c4e54ee4c4c47829cc6667d5d00ed8ea7bef1dcfeef0fce766f77752a2726c"
        fun model(heads: List<DwAsrModelHead>) = DwAsrModel(
            modelId = "x",
            quantisation = "int8",
            family = DwAsrModelFamily.NEMO_ENC_DEC_CTC,
            files = listOf(
                DwAsrModelFile("model-or.onnx", digest, 1L),
                DwAsrModelFile("tokens-or.txt", digest, 1L),
            ),
            heads = heads,
            upstreamVersion = "x",
            provenance = "x",
            languageNote = "x",
        )

        runCatching { model(listOf(DwAsrModelHead("or-IN", "model-or.onnx", "tokens-hi.txt"))) }
            .onSuccess { throw AssertionError("A head read an unpinned vocabulary file.") }
        runCatching { model(listOf(DwAsrModelHead("or-IN", "model-hi.onnx", "tokens-or.txt"))) }
            .onSuccess { throw AssertionError("A head opened an unpinned graph file.") }
        runCatching { model(emptyList()) }
            .onSuccess { throw AssertionError("A model with no head at all was accepted.") }
        runCatching {
            model(
                listOf(
                    DwAsrModelHead(null, "model-or.onnx", "tokens-or.txt"),
                    DwAsrModelHead(null, "model-or.onnx", "tokens-or.txt"),
                )
            )
        }.onSuccess { throw AssertionError("Two catch-all heads were accepted; headFor is then a coin toss.") }
        runCatching {
            model(
                listOf(
                    DwAsrModelHead("or-IN", "model-or.onnx", "tokens-or.txt"),
                    DwAsrModelHead("or_IN", "model-or.onnx", "tokens-or.txt"),
                )
            )
        }.onSuccess { throw AssertionError("or-IN and or_IN were accepted as two languages; they are one.") }
    }

    @Test
    fun headForPrefersTheLanguageAndRefusesRatherThanSubstituting() {
        val digest = "e7c4e54ee4c4c47829cc6667d5d00ed8ea7bef1dcfeef0fce766f77752a2726c"
        val perLanguage = DwAsrModel(
            modelId = "x",
            quantisation = "int8",
            family = DwAsrModelFamily.NEMO_ENC_DEC_CTC,
            files = listOf(
                DwAsrModelFile("model-or.onnx", digest, 1L),
                DwAsrModelFile("tokens-or.txt", digest, 1L),
                DwAsrModelFile("model-ml.onnx", digest, 1L),
                DwAsrModelFile("tokens-ml.txt", digest, 1L),
            ),
            heads = listOf(
                DwAsrModelHead("or", "model-or.onnx", "tokens-or.txt"),
                DwAsrModelHead("ml", "model-ml.onnx", "tokens-ml.txt"),
            ),
            upstreamVersion = "x",
            provenance = "x",
            languageNote = "x",
        )
        assertEquals("model-or.onnx", perLanguage.headFor("or-IN")?.graphFileName)
        assertEquals("model-ml.onnx", perLanguage.headFor("ml-IN")?.graphFileName)
        assertNull(
            "Hindi has no head in this artifact and must resolve to nothing. Substituting the Odia " +
                "head would return a fluent transcript in the wrong script, which a stage would store.",
            perLanguage.headFor("hi-IN"),
        )

        val single = DW_ASR_MODELS.single { it.family == DwAsrModelFamily.OMNILINGUAL_ASR_CTC }
        assertEquals(1, single.heads.size)
        assertNull("The pinned model's one head is the catch-all.", single.heads.first().languageTag)
        listOf("hi-IN", "or-IN", "en-IN").forEach { tag ->
            assertEquals(
                "A single-head model resolves every tag to its one graph.",
                single.heads.first().graphFileName,
                single.headFor(tag)?.graphFileName,
            )
        }
    }

    @Test
    fun everySpeechPackNamesOneLanguagePerHeadAndNoLanguageTheEngineLacks() {
        val lacking = listOf("ne-IN", "sa-IN", "kok-IN", "mni-IN", "ks-IN", "sd-IN")
        DW_ASR_SPEECH_PACKS.forEach { pack ->
            lacking.forEach { tag -> assertNull("${pack.modelId} answered for $tag", pack.headFor(tag)) }
            assertEquals(
                "Every file of ${pack.modelId} is served packed and opened unpacked.",
                pack.files.size,
                pack.files.count { it.packed != null },
            )
        }
        val offered = DW_ASR_SPEECH_PACKS.flatMap { pack -> pack.heads.mapNotNull { it.languageTag } }
        assertEquals("One language was given to two packs.", offered.distinct(), offered)
    }

    @Test
    fun aPackedFileUnpacksToItsPinnedSizeAndNeverPastIt() {
        val folder = Files.createTempDirectory("speech-pack").toFile()
        val content = ByteArray(200_000) { (it % 251).toByte() }
        val packed = File(folder, "hi-mr-ur.tzf.gz")
        GZIPOutputStream(packed.outputStream()).use { it.write(content) }
        val out = File(folder, "hi-mr-ur.tzf")

        dwAsrModelUnpack(packed, out, content.size.toLong())
        assertArrayEquals(content, out.readBytes())

        listOf(content.size - 1L, content.size + 1L).forEach { wrong ->
            assertTrue(
                "A file of ${content.size} bytes was accepted where $wrong were pinned.",
                runCatching { dwAsrModelUnpack(packed, out, wrong) }.isFailure,
            )
            assertTrue("More was written than the pinned size.", out.length() <= wrong)
        }
        folder.deleteRecursively()
    }

    @Test
    fun aLanguageIsAnsweredByTheFirstVerifiedModelThatServesItAndHasNotRefusedIt() {
        val pack = DW_ASR_SPEECH_PACKS.first()
        val whole = DW_ASR_MODELS.single { it.family == DwAsrModelFamily.OMNILINGUAL_ASR_CTC }
        fun plan(model: DwAsrModel) = DW_TIER1_CATALOGUE.single { it.modelId == whole.modelId }
            .copy(modelId = model.modelId, languages = listOf("hi-IN"))
        fun installed(model: DwAsrModel) =
            DwAsrModelStatus(DwAsrModelState.INSTALLED, model, model.files.map { it.sha256 })

        val plans = listOf(plan(pack), plan(whole))
        val both = listOf(installed(pack), installed(whole))
        fun chosen(statuses: List<DwAsrModelStatus>, tag: String = "hi-IN", refused: Set<Pair<String, String>> = emptySet()) =
            dwAsrModelStatusFor(tag, statuses, refused, plans)?.model?.modelId

        assertEquals(pack.modelId, chosen(both))
        assertEquals(whole.modelId, chosen(both, refused = setOf(pack.modelId to "hi-IN")))
        assertNull("Marathi has no measured plan here and may not be offered.", chosen(both, "mr-IN"))
        assertNull(chosen(listOf(DwAsrModelStatus(DwAsrModelState.NOT_INSTALLED, pack))))
    }
}

package com.designprototype.workshop.data

import java.nio.file.Files
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwImageModelsTest {

    private fun file(model: DwImageModel, bytes: Long = model.file.bytes, sha: String = model.file.sha256) =
        DwAsrManifestFile(
            fileName = model.file.fileName,
            url = "/api/${dwModelArtifactFilePath(model.artifactId, model.file.fileName)}",
            bytes = bytes,
            sha256 = sha,
            available = true,
        )

    private fun row(model: DwImageModel, files: List<DwAsrManifestFile> = listOf(file(model)), kind: String = "image") =
        DwModelArtifactRow(
            artifactId = model.artifactId,
            kind = kind,
            role = model.role.wire,
            minDeviceClass = model.minDeviceClass.name,
            requiredAbis = model.requiredAbis,
            available = true,
            totalBytes = model.file.bytes,
            files = files,
        )

    @Test
    fun theRoutePathsAreBareSegmentsUnderModelArtifacts() {
        assertEquals(
            "model-artifacts/teed-biped-5-opset17/files/model.fp32.onnx",
            dwModelArtifactFilePath("teed-biped-5-opset17", "model.fp32.onnx"),
        )
        assertEquals(
            "https://api.example/api/model-artifacts/teed-biped-5-opset17/files/model.fp32.onnx",
            dwModelArtifactFileUrl("https://api.example/api/", "teed-biped-5-opset17", "model.fp32.onnx"),
        )
        assertTrue(runCatching { dwModelArtifactFilePath("..", "model.fp32.onnx") }.isFailure)
        assertTrue(runCatching { dwModelArtifactFilePath("teed", "a/b.onnx") }.isFailure)
    }

    @Test
    fun theListingParsesWithUnknownFieldsIgnored() {
        val body = """
            {"artifacts":[{"artifactId":"teed-biped-5-opset17","kind":"image","role":"edge",
              "minDeviceClass":"SMALL_4GB","requiredAbis":[],"web":{"minDeviceMemoryGb":2,"requiresWebGpu":false},
              "available":true,"totalBytes":254585,
              "files":[{"fileName":"model.fp32.onnx","url":"/api/model-artifacts/teed-biped-5-opset17/files/model.fp32.onnx",
                "mediaType":"application/octet-stream","bytes":254585,
                "sha256":"040cd759d5a59d4718fd69a07bf555c6341e4a54ef39f449847d1526553777be","available":true}]}]}
        """.trimIndent()
        val listing = ApiClient.json.decodeFromString(DwModelArtifactListing.serializer(), body)
        val only = listing.artifacts.single()
        assertEquals("image", only.kind)
        assertEquals("edge", only.role)
        assertEquals("SMALL_4GB", only.minDeviceClass)
        assertEquals(254_585L, only.files.single().bytes)
        assertEquals(DwAsrManifestVerdict.AGREES, dwImageModelVerdict(only, DW_IMAGE_MODEL_TEED))
    }

    @Test
    fun theListingMustAgreeWithThePinOnSizeAndDigest() {
        val teed = DW_IMAGE_MODEL_TEED
        assertEquals(DwAsrManifestVerdict.AGREES, dwImageModelVerdict(row(teed), teed))
        assertEquals(DwAsrManifestVerdict.DISAGREES_ON_SIZE, dwImageModelVerdict(row(teed, listOf(file(teed, bytes = 1L))), teed))
        assertEquals(
            DwAsrManifestVerdict.DISAGREES_ON_DIGEST,
            dwImageModelVerdict(row(teed, listOf(file(teed, sha = "0".repeat(64)))), teed),
        )
        assertEquals(DwAsrManifestVerdict.NOT_PUBLISHED, dwImageModelVerdict(row(teed, listOf(file(teed, sha = ""))), teed))
        assertEquals(DwAsrManifestVerdict.FILE_MISSING, dwImageModelVerdict(row(teed, emptyList()), teed))
        assertEquals(DwAsrManifestVerdict.ARTIFACT_ABSENT, dwImageModelVerdict(row(teed, kind = "speech"), teed))
        assertEquals(DwAsrManifestVerdict.ARTIFACT_ABSENT, dwImageModelVerdict(null, teed))
        assertEquals(DwAsrManifestVerdict.NOT_PUBLISHED, dwImageModelVerdict(row(teed).copy(available = false), teed))
    }

    @Test
    fun onlyAVerifiedPartIsPromoted() {
        val root = Files.createTempDirectory("dw-image-store").toFile()
        try {
            val payload = "abc".toByteArray()
            val model = DW_IMAGE_MODEL_TEED.copy(
                file = DwAsrModelFile(
                    fileName = "model.fp32.onnx",
                    sha256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                    bytes = payload.size.toLong(),
                ),
            )
            val store = DwImageModelStore(root)
            store.dirFor(model).mkdirs()

            store.partFor(model).writeBytes("abd".toByteArray())
            assertEquals(DwImageModelInstallOutcome.DIGEST_MISMATCH, store.promote(model))
            assertFalse(store.partFor(model).exists())
            assertNull(store.installedFile(model))

            store.partFor(model).writeBytes("ab".toByteArray())
            assertEquals(2L, store.partialBytes(model))
            assertEquals(DwImageModelInstallOutcome.DIGEST_MISMATCH, store.promote(model))

            store.partFor(model).writeBytes(payload)
            assertEquals(DwImageModelInstallOutcome.INSTALLED, store.promote(model))
            assertTrue(store.verifyInstalled(model))
            assertEquals(
                DwImageModelInstallOutcome.ALREADY_INSTALLED,
                runBlocking { store.install(okhttp3.OkHttpClient(), "http://127.0.0.1:9/api/", model) },
            )

            store.fileFor(model).writeBytes("abd".toByteArray())
            assertFalse(store.verifyInstalled(model))
            store.remove(model)
            assertNull(store.installedFile(model))
        } finally {
            root.deleteRecursively()
        }
    }
}

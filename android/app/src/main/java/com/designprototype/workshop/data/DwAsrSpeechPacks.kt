package com.designprototype.workshop.data

private const val TINYASR_MODELS = "TelegramMessenger/TinyASR 0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239"

const val DW_ASR_SPEECH_PACK_CREDIT: String =
    "Small speech models: TinyASR by Telegram Messenger (Apache License 2.0), trained on YODAS v3 by " +
        "ESPnet (CC BY 3.0). Voice detection: Silero VAD (MIT)."

private val SILERO_VOICE_DETECTOR = DwAsrModelFile(
    fileName = "silero_vad.onnx",
    sha256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31",
    bytes = 2_204_103L,
    packed = DwAsrPackedFile(
        fileName = "silero_vad.onnx.gz",
        sha256 = "4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13",
        bytes = 1_936_861L,
    ),
)

private fun speechPack(
    group: String,
    languages: Map<String, String>,
    sha256: String,
    bytes: Long,
    packedSha256: String,
    packedBytes: Long,
): DwAsrModel {
    val graph = "$group.tzf"
    return DwAsrModel(
        modelId = "tinyasr-$group-0b8ad96c",
        quantisation = "int4",
        family = DwAsrModelFamily.TINYASR,
        files = listOf(
            DwAsrModelFile(
                fileName = graph,
                sha256 = sha256,
                bytes = bytes,
                packed = DwAsrPackedFile("$graph.gz", packedSha256, packedBytes),
            ),
            SILERO_VOICE_DETECTOR,
        ),
        heads = languages.map { (tag, code) ->
            DwAsrModelHead(
                languageTag = tag,
                graphFileName = graph,
                voiceFileName = SILERO_VOICE_DETECTOR.fileName,
                engineLanguage = code,
            )
        },
        upstreamVersion = "$TINYASR_MODELS, models/$graph.gz",
        provenance = "Downloaded 2026-12-31 from the Hugging Face repository TelegramMessenger/TinyASR " +
            "at the revision named here, which its own source repository links to, and kept byte for " +
            "byte. The packed file is what the server holds; the unpacked file is what the phone opens.",
        languageNote = "The file itself names the languages it takes, and the engine recognises in " +
            "one named language at a time. What is offered to a designer is the measured list in " +
            "DwModelPlan.languages and nothing else.",
    )
}

val DW_ASR_SPEECH_PACKS: List<DwAsrModel> = listOf(
    speechPack(
        group = "hi-mr-ur",
        languages = mapOf("hi-IN" to "hi", "mr-IN" to "mr", "ur-IN" to "ur"),
        sha256 = "8b936c34c4aa1857425c016e5e304db87419129d3509835fd539ade5ddd4a133",
        bytes = 42_916_681L,
        packedSha256 = "e3e961db0dfb0fc7508b70015280a1e7aae97d5a458840ca08b7d475e59a94ed",
        packedBytes = 31_845_582L,
    ),
    speechPack(
        group = "bn",
        languages = mapOf("bn-IN" to "bn"),
        sha256 = "4ffebaba81f6b29ea4a17e36c7027469b582ef53bd813c640176db3418bb8d04",
        bytes = 40_115_488L,
        packedSha256 = "acf676cdf33b97072f83224a5af7af105f1a4d86d7e448b6a4afc5d387cba791",
        packedBytes = 35_834_382L,
    ),
    speechPack(
        group = "gu-bn-pa-si-or-as",
        languages = mapOf("gu-IN" to "gu", "pa-IN" to "pa", "or-IN" to "or", "as-IN" to "as"),
        sha256 = "51e11a0bd0b8f4d5ca1f5fd30211fb9f5f06e9de6a19a7a14af079e7c96bbab1",
        bytes = 42_788_832L,
        packedSha256 = "5199fb8981ed019731d7baa1b078043607814b9c10ee76f0ef741a4583d9c83d",
        packedBytes = 38_290_793L,
    ),
    speechPack(
        group = "ta-te-kn-ml",
        languages = mapOf("ta-IN" to "ta", "te-IN" to "te", "kn-IN" to "kn", "ml-IN" to "ml"),
        sha256 = "f00f25e36f8c93b2fa5dc013551082da6084efc23154eab9f60aaf35500659e4",
        bytes = 43_324_246L,
        packedSha256 = "650a602c38c3472f0edc7aed79419fa059dc1b8887dc2e49e2333503add04853",
        packedBytes = 38_749_394L,
    ),
    speechPack(
        group = "en-es-it-pt",
        languages = mapOf("en-IN" to "en"),
        sha256 = "93d31b5893148bc52012611ad0075fd84d1b51eee5b32bac8fca39fa1c8afdf3",
        bytes = 36_923_569L,
        packedSha256 = "7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20",
        packedBytes = 32_201_841L,
    ),
)

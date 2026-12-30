package com.craftecosystem.speech.trial

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import java.io.BufferedInputStream
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.GZIPInputStream

const val TRIAL_RATE = 16_000
private const val DETECTOR = "silero_vad.onnx"

class TrialFiles(private val context: Context) {
    private val models = File(context.filesDir, "models").apply { mkdirs() }
    private val sounds = File(context.filesDir, "sounds").apply { mkdirs() }

    fun unpackBundled() {
        listOf("models" to models, "sounds" to sounds).forEach { (folder, target) ->
            context.assets.list(folder).orEmpty().forEach { name ->
                val out = File(target, name)
                if (!out.exists()) context.assets.open("$folder/$name").use { store(it, out) }
            }
        }
    }

    val detector: File get() = File(models, DETECTOR)

    fun modelFiles(): List<File> = models.listFiles { file -> file.name.endsWith(".tzf") }.orEmpty().sortedBy { it.name }

    fun soundFiles(): List<File> = sounds.listFiles { file -> file.name.endsWith(".wav") }.orEmpty().sortedBy { it.name }

    fun add(uri: Uri): File {
        val name = context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { row -> if (row.moveToFirst()) row.getString(0) else null }
            ?.substringAfterLast('/')
            ?: throw IOException("The file has no name.")
        val bare = name.removeSuffix(".gz")
        val target = when {
            bare.endsWith(".tzf") -> File(models, bare)
            bare.endsWith(".wav") -> File(sounds, bare)
            else -> throw IOException("Choose a .tzf model or a .wav sound file.")
        }
        val input = context.contentResolver.openInputStream(uri) ?: throw IOException("The file cannot be opened.")
        input.use { store(it, target) }
        return target
    }

    private fun store(input: InputStream, target: File) {
        val part = File(target.parentFile, ".${target.name}.part")
        val buffered = BufferedInputStream(input)
        buffered.mark(2)
        val packed = buffered.read() == 0x1f && buffered.read() == 0x8b
        buffered.reset()
        part.outputStream().use { out -> (if (packed) GZIPInputStream(buffered) else buffered).copyTo(out) }
        if (!part.renameTo(target)) throw IOException("${target.name} could not be stored.")
    }
}

fun readSound(file: File): FloatArray {
    val bytes = ByteBuffer.wrap(file.readBytes()).order(ByteOrder.LITTLE_ENDIAN)
    if (bytes.limit() < 44 || bytes.getInt(0) != 0x46464952) throw IOException("${file.name} is not a WAV file.")
    var at = 12
    var known = false
    while (at + 8 <= bytes.limit()) {
        val kind = bytes.getInt(at)
        val size = bytes.getInt(at + 4)
        val start = at + 8
        if (size < 0) break
        if (kind == 0x20746d66 && start + 16 <= bytes.limit()) {
            known = bytes.getShort(start).toInt() == 1 && bytes.getShort(start + 2).toInt() == 1 &&
                bytes.getInt(start + 4) == TRIAL_RATE && bytes.getShort(start + 14).toInt() == 16
        }
        if (kind == 0x61746164) {
            if (!known) throw IOException("${file.name} must be mono, 16 kHz, 16 bits.")
            val count = minOf(size, bytes.limit() - start) / 2
            return FloatArray(count) { bytes.getShort(start + 2 * it) / 32768f }
        }
        at = start + size + size % 2
    }
    throw IOException("${file.name} has no sound in it.")
}

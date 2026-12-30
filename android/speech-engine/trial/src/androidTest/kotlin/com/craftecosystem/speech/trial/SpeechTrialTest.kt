package com.craftecosystem.speech.trial

import android.content.Intent
import android.util.Log
import android.widget.Button
import android.widget.Spinner
import android.widget.TextView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.craftecosystem.speech.SpeechEngine
import com.craftecosystem.speech.SpeechEngineException
import com.craftecosystem.speech.SpeechSettings
import com.craftecosystem.speech.spokenText
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.FixMethodOrder
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.MethodSorters

@RunWith(AndroidJUnit4::class)
@FixMethodOrder(MethodSorters.NAME_ASCENDING)
class SpeechTrialTest {
    private val tag = "SPEECHTRIAL"
    private val instrumentation = InstrumentationRegistry.getInstrumentation()

    private fun <T> onScreen(work: () -> T): T {
        var result: Result<T>? = null
        instrumentation.runOnMainSync { result = runCatching(work) }
        return result!!.getOrThrow()
    }

    private fun waitFor(activity: SpeechTrialActivity, start: String): String {
        val until = System.currentTimeMillis() + 180_000
        while (System.currentTimeMillis() < until) {
            val (line, free) = onScreen {
                activity.findViewById<TextView>(R.id.trial_figures).text.toString() to
                    activity.findViewById<Button>(R.id.trial_live).isEnabled
            }
            assertFalse(line, line.startsWith("failed"))
            if (free && line.startsWith(start)) return line
            Thread.sleep(100)
        }
        throw AssertionError("The screen did not reach \"$start\"")
    }

    private fun choose(activity: SpeechTrialActivity, view: Int, value: String) = onScreen {
        val spinner = activity.findViewById<Spinner>(view)
        val index = (0 until spinner.count).first { spinner.getItemAtPosition(it) == value }
        spinner.setSelection(index)
    }

    @Test
    fun aTheScreenReadsTheSentencesLiveAndWhole() {
        val intent = Intent(instrumentation.targetContext, SpeechTrialActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val activity = instrumentation.startActivitySync(intent) as SpeechTrialActivity
        try {
            Log.i(tag, waitFor(activity, "unpacked"))
            choose(activity, R.id.trial_model, "hi-mr-ur.tzf")
            Log.i(tag, waitFor(activity, "ready model=hi-mr-ur"))
            choose(activity, R.id.trial_language, "hi")
            for (clip in listOf("hi_in-1.wav", "hi_in-2.wav", "hi_in-3.wav")) {
                choose(activity, R.id.trial_sound, clip)
                instrumentation.waitForIdleSync()
                for (button in listOf(R.id.trial_live, R.id.trial_file)) {
                    onScreen { activity.findViewById<Button>(button).performClick() }
                    val line = waitFor(activity, "done")
                    val text = onScreen { activity.findViewById<TextView>(R.id.trial_text).text.toString() }
                    Log.i(tag, "$clip $line")
                    Log.i(tag, "$clip text=$text")
                    assertTrue("$clip gave no Devanagari text: $text", text.any { it in '\u0900'..'\u097F' })
                }
            }
        } finally {
            onScreen { activity.finish() }
            instrumentation.waitForIdleSync()
        }
    }

    @Test
    fun wrongInputIsRefusedAndTheEngineGoesOn() {
        val context = instrumentation.targetContext
        val files = TrialFiles(context).apply { unpackBundled() }
        val model = files.modelFiles().first { it.name == "hi-mr-ur.tzf" }
        val broken = File(context.cacheDir, "broken.tzf")

        fun refused(work: () -> Unit) {
            val failure = assertThrows(SpeechEngineException::class.java) { work() }
            Log.i(tag, "refused: ${failure.message}")
        }

        refused { SpeechEngine(File(context.cacheDir, "missing.tzf"), files.detector) }
        refused { SpeechEngine(files.detector, files.detector) }
        refused { SpeechEngine(model, model) }
        for (length in listOf(0, 100, 5_000, 20_000_000)) {
            model.inputStream().use { input ->
                broken.outputStream().use { out -> out.write(input.readNBytesCompat(length)) }
            }
            refused { SpeechEngine(broken, files.detector) }
        }
        broken.delete()

        val engine = SpeechEngine(model, files.detector)
        refused { engine.live(SpeechSettings("ne")) }
        refused { engine.live(SpeechSettings("")) }
        refused { engine.live(SpeechSettings("hi,mr")) }
        val live = engine.live(SpeechSettings("hi"))
        refused { live.push(floatArrayOf(Float.NaN)) }
        refused { live.push(FloatArray(10), 11) }
        refused { live.push(FloatArray(10), -1) }
        live.push(FloatArray(0))
        live.push(FloatArray(TRIAL_RATE) { if (it % 2 == 0) 1e30f else -1e30f })
        live.finish()
        refused { live.push(FloatArray(10)) }
        refused { live.finish() }
        live.close()
        live.close()
        refused { live.push(FloatArray(10)) }

        val sound = readSound(files.soundFiles().first { it.name == "hi_in-1.wav" })
        fun whole(phrases: List<String> = emptyList()): String =
            engine.recording(SpeechSettings("hi", phrases = phrases)).use { recording ->
                recording.push(sound)
                recording.finish()
                generateSequence { recording.next() }.toList().joinToString(" ") { spokenText(it.settled) }
            }
        val text = whole()
        assertTrue(text.isNotBlank())
        assertEquals(text, whole())
        Log.i(tag, "with craft words: ${whole(listOf("बगरू", "दाबू", "", "\u0000", "🙂"))}")

        val left = engine.live(SpeechSettings("hi"))
        engine.close()
        engine.close()
        left.close()
        refused { left.push(FloatArray(10)) }
        refused { engine.live(SpeechSettings("hi")) }
    }

    private fun java.io.InputStream.readNBytesCompat(count: Int): ByteArray {
        val bytes = ByteArray(count)
        var at = 0
        while (at < count) {
            val got = read(bytes, at, count - at)
            if (got < 0) break
            at += got
        }
        return bytes.copyOf(at)
    }
}

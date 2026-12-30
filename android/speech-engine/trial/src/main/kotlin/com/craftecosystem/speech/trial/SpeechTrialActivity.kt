package com.craftecosystem.speech.trial

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Bundle
import android.view.View
import android.view.WindowInsets
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import com.craftecosystem.speech.SpeechEngine
import com.craftecosystem.speech.SpeechSettings
import java.io.File
import java.util.concurrent.Executors

class SpeechTrialActivity : Activity() {
    private val worker = Executors.newSingleThreadExecutor()
    private lateinit var files: TrialFiles
    private lateinit var model: Spinner
    private lateinit var language: Spinner
    private lateinit var sound: Spinner
    private lateinit var asSpoken: CheckBox
    private lateinit var words: EditText
    private lateinit var text: TextView
    private lateinit var figures: TextView
    private lateinit var microphone: Button
    private lateinit var starters: List<View>

    private var engine: SpeechEngine? = null
    private var loaded: File? = null

    @Volatile
    private var listening = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        files = TrialFiles(this)
        setContentView(screen())
        work("Unpacking the models") {
            files.unpackBundled()
            runOnUiThread(::showFiles)
            show(figures, "unpacked memory=${memoryMegabytes("VmRSS")}MB")
        }
    }

    private fun screen(): View {
        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(32, 32, 32, 32)
        }
        fun <T : View> add(view: T, viewId: Int = View.NO_ID): T = view.also {
            it.id = viewId
            column.addView(it)
        }
        fun label(caption: String) = add(TextView(this).apply { text = caption })
        fun button(caption: String, viewId: Int = View.NO_ID, action: () -> Unit) =
            add(Button(this).apply { text = caption; setOnClickListener { action() } }, viewId)

        label("Model")
        model = add(Spinner(this), R.id.trial_model)
        label("Language")
        language = add(Spinner(this), R.id.trial_language)
        label("Sound file (WAV, mono, 16 kHz)")
        sound = add(Spinner(this), R.id.trial_sound)
        val pick = button("Add a model or sound file", action = ::pickFile)
        asSpoken = add(CheckBox(this).apply { text = "Live at the speed of speech"; isChecked = true }, R.id.trial_as_spoken)
        words = add(EditText(this).apply { hint = "Craft words, separated by commas" }, R.id.trial_words)
        val live = button("Read the file live", R.id.trial_live) { read(live = true) }
        val file = button("Read the file whole", R.id.trial_file) { read(live = false) }
        microphone = button("Speak", R.id.trial_microphone, ::toggleMicrophone)
        text = add(TextView(this).apply { textSize = 20f; setTextIsSelectable(true) }, R.id.trial_text)
        figures = add(TextView(this).apply { setTextIsSelectable(true) }, R.id.trial_figures)
        label(getString(R.string.credits))
        starters = listOf(model, language, sound, pick, live, file)
        model.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) = load()
            override fun onNothingSelected(parent: AdapterView<*>?) = Unit
        }
        return ScrollView(this).apply {
            addView(column)
            setOnApplyWindowInsetsListener { view, insets ->
                if (android.os.Build.VERSION.SDK_INT >= 30) {
                    val bars = insets.getInsets(WindowInsets.Type.systemBars())
                    view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
                }
                insets
            }
        }
    }

    private fun choices(spinner: Spinner, values: List<String>) {
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, values)
    }

    private fun showFiles() {
        choices(sound, files.soundFiles().map { it.name })
        choices(model, listOf("Choose a model") + files.modelFiles().map { it.name })
    }

    private fun load() {
        val wanted = files.modelFiles().firstOrNull { it.name == model.selectedItem } ?: return
        if (wanted == loaded) return
        work("Loading ${wanted.name}") {
            engine?.close()
            engine = null
            loaded = null
            val begun = System.nanoTime()
            val opened = SpeechEngine(wanted, files.detector)
            engine = opened
            loaded = wanted
            val line = "ready model=${wanted.name} load=${(System.nanoTime() - begun) / 1_000_000}ms " +
                "memory=${memoryMegabytes("VmRSS")}MB peak=${memoryMegabytes("VmHWM")}MB"
            runOnUiThread { choices(language, opened.languages) }
            show(figures, line)
        }
    }

    private fun show(view: TextView, value: String) = runOnUiThread { view.text = value }

    private fun work(title: String, task: () -> Unit) {
        starters.forEach { it.isEnabled = false }
        figures.text = title
        worker.execute {
            try {
                task()
            } catch (failure: Exception) {
                show(figures, "failed ${failure.message}")
            }
            runOnUiThread { starters.forEach { it.isEnabled = true } }
        }
    }

    private fun settings() = SpeechSettings(
        language = language.selectedItem as? String ?: "",
        phrases = words.text.split(',').map { it.trim() }.filter { it.isNotEmpty() },
    )

    private fun read(live: Boolean) {
        val chosen = files.soundFiles().firstOrNull { it.name == sound.selectedItem } ?: return
        val settings = settings()
        val spoken = asSpoken.isChecked
        text.text = ""
        work("Reading ${chosen.name}") {
            val current = engine ?: error("no model is loaded")
            val pcm = readSound(chosen)
            val run = TrialRun(if (live) "live" else "file") { show(text, it) }
            val result = if (live) {
                current.live(settings).use { run.live(it, pcm, spoken) }
            } else {
                current.recording(settings).use { run.recording(it, pcm) }
            }
            show(figures, "done ${result.line()}")
        }
    }

    private fun toggleMicrophone() {
        if (listening) {
            listening = false
            return
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), MICROPHONE_REQUEST)
            return
        }
        listen()
    }

    @SuppressLint("MissingPermission")
    private fun listen() {
        val settings = settings()
        listening = true
        microphone.text = "Stop"
        text.text = ""
        work("Listening") {
            val block = FloatArray(TRIAL_RATE / 10)
            val room = AudioRecord.getMinBufferSize(TRIAL_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_FLOAT)
            val recorder = AudioRecord(
                MediaRecorder.AudioSource.VOICE_RECOGNITION, TRIAL_RATE, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_FLOAT, maxOf(room, TRIAL_RATE * Float.SIZE_BYTES * 10),
            )
            try {
                val current = engine ?: error("no model is loaded")
                val run = TrialRun("microphone") { show(text, it) }
                current.live(settings).use { live ->
                    recorder.startRecording()
                    while (listening) {
                        val count = recorder.read(block, 0, block.size, AudioRecord.READ_BLOCKING)
                        if (count < 0) error("the microphone stopped with code $count")
                        run.step(live, block, count)
                    }
                    recorder.stop()
                    show(figures, "done ${run.end(live).line()}")
                }
            } finally {
                recorder.release()
                listening = false
                runOnUiThread { microphone.text = "Speak" }
            }
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == MICROPHONE_REQUEST && grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) listen()
    }

    private fun pickFile() {
        startActivityForResult(
            Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), FILE_REQUEST,
        )
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        val uri = data?.data ?: return
        if (requestCode != FILE_REQUEST || resultCode != RESULT_OK) return
        work("Copying the file") {
            val added = files.add(uri)
            runOnUiThread(::showFiles)
            show(figures, "added ${added.name}")
        }
    }

    override fun onDestroy() {
        listening = false
        worker.execute { engine?.close() }
        worker.shutdown()
        super.onDestroy()
    }

    private companion object {
        const val MICROPHONE_REQUEST = 1
        const val FILE_REQUEST = 2
    }
}

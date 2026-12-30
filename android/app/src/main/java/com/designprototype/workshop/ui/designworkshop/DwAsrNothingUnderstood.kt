package com.designprototype.workshop.ui.designworkshop

import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.data.DW_DICTATION_MODEL_STOPPED
import com.designprototype.workshop.data.DW_DICTATION_NOTHING_UNDERSTOOD
import com.designprototype.workshop.data.DwAsrHeard
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwDictationWaveFile
import com.designprototype.workshop.data.dwWriteDictationWave
import com.designprototype.workshop.ui.AudioPlayer
import com.designprototype.workshop.ui.MediaDownloadButton
import com.designprototype.workshop.ui.MediaDownloadNotice
import com.designprototype.workshop.ui.Text
import com.designprototype.workshop.ui.field
import com.designprototype.workshop.ui.rememberMediaDownloader
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

@Composable
internal fun DwNothingUnderstoodDialog(
    heard: DwAsrHeard.NothingUnderstood,
    onSpeakAgain: () -> Unit,
    onClose: () -> Unit,
) {
    val context = LocalContext.current.applicationContext
    val downloader = rememberMediaDownloader()
    var recording by remember(heard) { mutableStateOf<File?>(null) }
    var unwritten by remember(heard) { mutableStateOf(false) }

    LaunchedEffect(heard) {
        val file = dwDictationWaveFile(context)
        val written = withContext(Dispatchers.IO) {
            attempt { dwWriteDictationWave(heard.sound, DwAsrSpeechModel.DW_ASR_SAMPLE_RATE, file) }
        }
        if (written.isSuccess) recording = file else unwritten = true
    }

    fun leave(next: () -> Unit) {
        recording?.let { val _ = attempt { it.delete() } }
        next()
    }

    AlertDialog(
        onDismissRequest = {},
        title = { Text("Nothing was written") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    when {
                        unwritten -> "Nothing was written, and this phone has no room to keep the recording."
                        heard.failure != null -> DW_DICTATION_MODEL_STOPPED
                        else -> DW_DICTATION_NOTHING_UNDERSTOOD
                    },
                    color = MaterialTheme.field.body,
                    style = MaterialTheme.typography.bodyMedium,
                )
                recording?.let { file ->
                    AudioPlayer(Uri.fromFile(file), Modifier)
                    MediaDownloadButton(
                        fileName = "voice note",
                        onDownload = { downloader.save(Uri.fromFile(file), null, "audio/wav", file.lastModified()) },
                    )
                }
                MediaDownloadNotice(downloader)
            }
        },
        confirmButton = {
            TextButton(onClick = { leave(onSpeakAgain) }) { Text("Speak again") }
        },
        dismissButton = {
            TextButton(onClick = { leave(onClose) }) { Text("Delete recording") }
        },
    )
}

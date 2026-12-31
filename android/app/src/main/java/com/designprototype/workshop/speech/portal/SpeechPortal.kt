package com.designprototype.workshop.speech.portal

import android.net.Uri
import androidx.compose.runtime.Composable
import com.designprototype.workshop.ui.MediaDownloadButton
import com.designprototype.workshop.ui.MediaDownloadNotice
import com.designprototype.workshop.ui.rememberMediaDownloader
import java.io.File

const val SPEECH_SETTINGS: String = "Settings under Speech & AI, Offline dictation"

@Composable
fun SaveRecording(recording: File, name: String) {
    val downloader = rememberMediaDownloader()
    MediaDownloadButton(
        fileName = name,
        onDownload = { downloader.save(Uri.fromFile(recording), name, "audio/wav") },
    )
    MediaDownloadNotice(downloader)
}

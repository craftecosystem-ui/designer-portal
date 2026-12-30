package com.designprototype.workshop.speech

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.ui.FieldLinearProgressIndicator
import com.designprototype.workshop.ui.Text
import com.designprototype.workshop.ui.field

internal fun speechStageLabel(stage: SpeechPackStage): String = when (stage) {
    SpeechPackStage.LOOKING -> "Looking"
    SpeechPackStage.ABSENT -> "Not on this phone"
    SpeechPackStage.FETCHING -> "Downloading"
    SpeechPackStage.CHECKING -> "Unpacking"
    SpeechPackStage.READY -> "Ready"
}

@Composable
fun SpeechPackList(modifier: Modifier = Modifier) {
    val context = LocalContext.current.applicationContext
    if (SpeechShelf.packs.isEmpty()) return
    LaunchedEffect(Unit) { SpeechShelf.look(context) }
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(
            "Speech packs write while you speak, without a connection. Your voice stays on this phone.",
            color = MaterialTheme.field.body,
            style = MaterialTheme.typography.bodyMedium,
        )
        SpeechShelf.packs.forEach { SpeechPackCard(it) }
        Text(SPEECH_PACK_CREDIT, color = MaterialTheme.field.muted, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun SpeechPackCard(pack: SpeechPack) {
    val context = LocalContext.current.applicationContext
    val status = SpeechShelf.status(pack)
    val names = SpeechShelf.languagesOf(pack).joinToString(", ") { it.name }
    val muted = MaterialTheme.field.muted
    val small = MaterialTheme.typography.bodySmall
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(names, Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
            Text(
                speechStageLabel(status.stage),
                color = if (status.stage == SpeechPackStage.READY) MaterialTheme.field.success else muted,
                style = small,
            )
        }
        Text(speechPackSizes(pack), color = muted, style = small)
        if (status.stage == SpeechPackStage.FETCHING || status.stage == SpeechPackStage.CHECKING) {
            FieldLinearProgressIndicator(
                progress = { if (status.total == 0L) 0f else (status.moved.toFloat() / status.total).coerceIn(0f, 1f) },
                modifier = Modifier.fillMaxWidth(),
            )
            Text("${speechSize(status.moved)} of ${speechSize(status.total)}", color = muted, style = small)
        }
        status.problem?.let { Text(it, color = MaterialTheme.colorScheme.error, style = small) }
        val begun = status.stage == SpeechPackStage.ABSENT && status.moved > 0L
        if (begun) Text("${speechSize(status.moved)} has arrived and is kept.", color = muted, style = small)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            when (status.stage) {
                SpeechPackStage.LOOKING -> Unit

                SpeechPackStage.ABSENT -> {
                    Button(onClick = { SpeechShelf.install(context, pack) }) {
                        Text(
                            when {
                                begun -> "Resume"
                                status.problem != null -> "Try again"
                                else -> "Download"
                            },
                        )
                    }
                    if (begun) {
                        OutlinedButton(onClick = { SpeechShelf.stop(context, pack, keepWhatArrived = false) }) {
                            Text("Cancel")
                        }
                    }
                }

                SpeechPackStage.FETCHING, SpeechPackStage.CHECKING -> {
                    OutlinedButton(onClick = { SpeechShelf.stop(context, pack, keepWhatArrived = true) }) { Text("Pause") }
                    OutlinedButton(onClick = { SpeechShelf.stop(context, pack, keepWhatArrived = false) }) { Text("Cancel") }
                }

                SpeechPackStage.READY ->
                    OutlinedButton(onClick = { SpeechShelf.remove(context, pack) }) {
                        Text("Remove", color = MaterialTheme.colorScheme.error)
                    }
            }
        }
    }
}

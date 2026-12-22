package com.designprototype.workshop.ui.designworkshop

import android.content.Context
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.data.DW_OUTCOMES_PHOTOS_FAILED
import com.designprototype.workshop.data.DW_OUTCOME_MEDIA_LINK
import com.designprototype.workshop.data.DW_OUTCOME_PHOTOS_PER_FILING
import com.designprototype.workshop.data.DwOutcomeFollowUpDto
import com.designprototype.workshop.data.DwOutcomePhotosRequest
import com.designprototype.workshop.data.DwOutcomesClient
import com.designprototype.workshop.data.MediaFileDto
import com.designprototype.workshop.data.WorkshopRepository
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwOutcomeDayText
import com.designprototype.workshop.ui.ActionRow
import com.designprototype.workshop.ui.FieldCircularProgressIndicator
import com.designprototype.workshop.ui.MediaThumb
import com.designprototype.workshop.ui.MediaViewerDialog
import com.designprototype.workshop.ui.Text
import kotlinx.coroutines.launch

private suspend fun uploadOutcomePhotos(
    appContext: Context,
    repository: WorkshopRepository,
    ready: OutcomesLoad.Ready,
    followUp: DwOutcomeFollowUpDto,
    uris: List<Uri>,
    onProgress: (Int) -> Unit,
): String? {
    val ids = mutableListOf<String>()
    var firstError: Throwable? = null
    uris.forEachIndexed { index, uri ->
        attempt {
            repository.uploadMedia(
                context = appContext,
                uri = uri,
                linkedRecordType = DW_OUTCOME_MEDIA_LINK,
                linkedRecordId = followUp.id,
                caption = null,
                location = null,
                titleHint = ready.data.workshopTitle.ifBlank { null },
                batchIndex = index + 1,
                processingRequests = emptyList(),
            )
        }.onSuccess { ids.add(it.id) }.onFailure { if (firstError == null) firstError = it }
        onProgress(index + 1)
    }
    ids.chunked(DW_OUTCOME_PHOTOS_PER_FILING).forEach { batch ->
        attempt { DwOutcomesClient.of(appContext).fileOutcomePhotos(ready.remoteId, followUp.checkpoint, DwOutcomePhotosRequest(batch)) }
            .onFailure { return outcomesFailure(repository, it, DW_OUTCOMES_PHOTOS_FAILED) }
    }
    val failed = uris.size - ids.size
    val error = firstError
    return when {
        failed == 0 -> null
        ids.isEmpty() && error != null -> outcomesFailure(repository, error, DW_OUTCOMES_PHOTOS_FAILED)
        else -> "$failed of ${uris.size} photos didn't upload. Try them again."
    }
}

@Composable
internal fun OutcomePhotos(
    repository: WorkshopRepository,
    ready: OutcomesLoad.Ready,
    followUp: DwOutcomeFollowUpDto,
    canEdit: Boolean,
) {
    val appContext = LocalContext.current.applicationContext
    val scope = rememberCoroutineScope()
    var photos by remember(followUp.id) { mutableStateOf<List<MediaFileDto>>(emptyList()) }
    var generation by remember(followUp.id) { mutableIntStateOf(0) }
    var progress by remember(followUp.id) { mutableStateOf<Pair<Int, Int>?>(null) }
    var problem by remember(followUp.id) { mutableStateOf<String?>(null) }
    LaunchedEffect(followUp.id, generation) {
        attempt { repository.mediaForRecord(DW_OUTCOME_MEDIA_LINK, followUp.id) }
            .onSuccess { found -> photos = found.filter { !it.url.isNullOrBlank() } }
    }
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.GetMultipleContents()) { uris ->
        if (uris.isEmpty() || progress != null) return@rememberLauncherForActivityResult
        problem = null
        progress = 0 to uris.size
        scope.launch {
            problem = uploadOutcomePhotos(appContext, repository, ready, followUp, uris) { done -> progress = done to uris.size }
            progress = null
            generation++
        }
    }
    OutcomeSection("Photos") {
        OutcomePhotoList(photos)
        progress?.let { (done, total) -> OutcomeUploading(done, total) }
        problem?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
        if (canEdit) {
            ActionRow {
                OutlinedButton(onClick = { pick.launch("image/*") }, enabled = progress == null) {
                    OutcomeButtonLabel(if (progress != null) "Uploading…" else "Add photos", busy = progress != null)
                }
            }
        }
    }
}

@Composable
private fun OutcomeUploading(done: Int, total: Int) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        FieldCircularProgressIndicator(modifier = Modifier.size(18.dp))
        OutcomeHint("Uploading $done of $total…")
    }
}

@Composable
private fun OutcomePhotoList(photos: List<MediaFileDto>) {
    var viewing by remember { mutableStateOf<MediaFileDto?>(null) }
    if (photos.isEmpty()) OutcomeHint("No photos yet.")
    photos.forEach { media ->
        key(media.id) {
            MediaThumb(
                uri = Uri.parse(media.url.orEmpty()),
                mediaType = media.mediaType,
                title = media.caption?.takeIf { it.isNotBlank() } ?: media.originalFilename,
                subtitle = dwOutcomeDayText(media.createdAt),
                onOpen = { viewing = media },
            )
        }
    }
    viewing?.let { media ->
        MediaViewerDialog(uri = Uri.parse(media.url.orEmpty()), mediaType = media.mediaType, onDismiss = { viewing = null })
    }
}

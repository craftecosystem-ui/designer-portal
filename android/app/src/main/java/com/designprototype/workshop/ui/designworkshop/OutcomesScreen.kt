package com.designprototype.workshop.ui.designworkshop

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.RegisterUnsavedGuard
import com.designprototype.workshop.analytics.ScreenAction
import com.designprototype.workshop.analytics.trackAction
import com.designprototype.workshop.data.DW_OUTCOMES_EMPTY_TITLE
import com.designprototype.workshop.data.DW_OUTCOMES_LOADING
import com.designprototype.workshop.data.DW_OUTCOMES_LOAD_FAILED
import com.designprototype.workshop.data.DW_OUTCOMES_LOCAL_ONLY
import com.designprototype.workshop.data.DW_OUTCOMES_NO_CLOSE_DATE
import com.designprototype.workshop.data.DW_OUTCOMES_OFFLINE
import com.designprototype.workshop.data.DW_OUTCOMES_SAVED
import com.designprototype.workshop.data.DW_OUTCOMES_SAVE_FAILED
import com.designprototype.workshop.data.DW_OUTCOMES_SUBTITLE
import com.designprototype.workshop.data.DW_OUTCOMES_TITLE
import com.designprototype.workshop.data.DW_OUTCOME_RECORDED
import com.designprototype.workshop.data.DW_OUTCOME_UNREACHABLE
import com.designprototype.workshop.data.DwOutcomeFollowUpDto
import com.designprototype.workshop.data.DwOutcomeReportRowDto
import com.designprototype.workshop.data.DwOutcomeSaveRequest
import com.designprototype.workshop.data.DwOutcomeStanding
import com.designprototype.workshop.data.DwOutcomesClient
import com.designprototype.workshop.data.DwOutcomesDto
import com.designprototype.workshop.data.Naming
import com.designprototype.workshop.data.ReadCache
import com.designprototype.workshop.data.WorkshopDraftStore
import com.designprototype.workshop.data.WorkshopRepository
import com.designprototype.workshop.data.apiErrorMessage
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwOutcomeDayText
import com.designprototype.workshop.data.dwOutcomeDefaultCheckpoint
import com.designprototype.workshop.data.dwOutcomeEarlierEvents
import com.designprototype.workshop.data.dwOutcomeOrdered
import com.designprototype.workshop.data.dwOutcomeRecordedLine
import com.designprototype.workshop.data.dwOutcomeReportLine
import com.designprototype.workshop.data.dwOutcomeSeedHint
import com.designprototype.workshop.data.dwOutcomeSeedSource
import com.designprototype.workshop.data.dwOutcomeStanding
import com.designprototype.workshop.data.isConnectionFailure
import com.designprototype.workshop.data.isLocalOnlyWorkshop
import com.designprototype.workshop.data.readCacheNotice
import com.designprototype.workshop.questionnaire.ui.SegmentedChoice
import com.designprototype.workshop.ui.ActionRow
import com.designprototype.workshop.ui.CachedCopyNote
import com.designprototype.workshop.ui.FieldCircularProgressIndicator
import com.designprototype.workshop.ui.SelectOption
import com.designprototype.workshop.ui.Text
import com.designprototype.workshop.ui.field
import java.time.LocalDate
import kotlinx.coroutines.launch
import retrofit2.HttpException

internal sealed interface OutcomesLoad {
    data object Reading : OutcomesLoad
    data object LocalOnly : OutcomesLoad
    data class Failed(val message: String) : OutcomesLoad
    data class Ready(val remoteId: String, val data: DwOutcomesDto, val cachedNote: String?) : OutcomesLoad
}

private data class OutcomeConflict(val status: String, val message: String)

private sealed interface OutcomeSaved {
    data object Done : OutcomeSaved
    data class Stale(val message: String) : OutcomeSaved
    data class Refused(val message: String) : OutcomeSaved
}

internal fun outcomesFailure(repository: WorkshopRepository, error: Throwable, fallback: String): String =
    if (repository.isConnectionFailure(error)) DW_OUTCOMES_OFFLINE else error.apiErrorMessage(fallback)

private suspend fun readOutcomes(appContext: Context, repository: WorkshopRepository, workshopId: String): OutcomesLoad {
    val remoteId = WorkshopDraftStore.load(appContext, workshopId)?.remoteId
        ?: workshopId.takeUnless { isLocalOnlyWorkshop(it) }
        ?: return OutcomesLoad.LocalOnly
    return attempt {
        ReadCache.read(appContext, "outcomes:$remoteId", DwOutcomesDto.serializer()) {
            DwOutcomesClient.of(appContext).outcomes(remoteId)
        }
    }.fold(
        onSuccess = { read -> OutcomesLoad.Ready(remoteId, read.value, if (read.fromCache) readCacheNotice(read.cachedAt) else null) },
        onFailure = { error -> OutcomesLoad.Failed(outcomesFailure(repository, error, DW_OUTCOMES_LOAD_FAILED)) },
    )
}

private suspend fun freshFollowUp(appContext: Context, remoteId: String, checkpoint: String): Result<Pair<DwOutcomesDto, DwOutcomeFollowUpDto>> =
    attempt { DwOutcomesClient.of(appContext).outcomes(remoteId) }.mapCatching { fresh ->
        fresh to (fresh.followUps.firstOrNull { it.checkpoint == checkpoint } ?: error(DW_OUTCOMES_LOAD_FAILED))
    }

private suspend fun sendOutcome(
    appContext: Context,
    repository: WorkshopRepository,
    remoteId: String,
    checkpoint: String,
    request: DwOutcomeSaveRequest,
): OutcomeSaved = attempt { DwOutcomesClient.of(appContext).saveOutcome(remoteId, checkpoint, request) }.fold(
    onSuccess = { OutcomeSaved.Done },
    onFailure = { error ->
        val message = outcomesFailure(repository, error, DW_OUTCOMES_SAVE_FAILED)
        if ((error as? HttpException)?.code() == 409) OutcomeSaved.Stale(message) else OutcomeSaved.Refused(message)
    },
)

@Composable
fun OutcomesScreen(
    repository: WorkshopRepository,
    workshopId: String,
    onMessage: (String) -> Unit,
    onError: (String) -> Unit,
) {
    val appContext = LocalContext.current.applicationContext
    var reload by remember(workshopId) { mutableIntStateOf(0) }
    var load by remember(workshopId) { mutableStateOf<OutcomesLoad>(OutcomesLoad.Reading) }
    LaunchedEffect(workshopId, reload) {
        if (load !is OutcomesLoad.Ready) load = OutcomesLoad.Reading
        load = readOutcomes(appContext, repository, workshopId)
    }
    Column(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        OutcomesHeader()
        when (val state = load) {
            OutcomesLoad.Reading -> OutcomesReading()
            OutcomesLoad.LocalOnly -> OutcomeHint(DW_OUTCOMES_LOCAL_ONLY)
            is OutcomesLoad.Failed -> OutcomesFailed(state.message) { reload++ }
            is OutcomesLoad.Ready -> OutcomesBody(repository, state, onMessage, onError) { reload++ }
        }
    }
}

@Composable
private fun OutcomesHeader() {
    Text(
        DW_OUTCOMES_TITLE,
        display = true,
        color = MaterialTheme.colorScheme.onSurface,
        style = MaterialTheme.typography.headlineSmall,
    )
    OutcomeHint(DW_OUTCOMES_SUBTITLE)
}

@Composable
private fun OutcomesReading() {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        FieldCircularProgressIndicator(modifier = Modifier.size(18.dp))
        OutcomeHint(DW_OUTCOMES_LOADING)
    }
}

@Composable
private fun OutcomesFailed(message: String, onRetry: () -> Unit) {
    Text(message, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium)
    ActionRow {
        OutlinedButton(onClick = onRetry) { Text("Try again") }
    }
}

@Composable
private fun OutcomesBody(
    repository: WorkshopRepository,
    ready: OutcomesLoad.Ready,
    onMessage: (String) -> Unit,
    onError: (String) -> Unit,
    onReload: () -> Unit,
) {
    val data = ready.data
    ready.cachedNote?.let { CachedCopyNote(it) }
    if (data.followUps.isEmpty()) {
        Text(DW_OUTCOMES_EMPTY_TITLE, display = true, color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.titleMedium)
        OutcomeHint(DW_OUTCOMES_NO_CLOSE_DATE)
        return
    }
    val today = remember { LocalDate.now(Naming.IST) }
    val ordered = remember(data.followUps) { dwOutcomeOrdered(data.followUps) }
    val fallback = remember(data.followUps) { dwOutcomeDefaultCheckpoint(data.followUps, today) }
    var picked by rememberSaveable(ready.remoteId) { mutableStateOf<String?>(null) }
    var dirty by remember { mutableStateOf(false) }
    var asking by remember { mutableStateOf<String?>(null) }
    val selected = ordered.firstOrNull { it.checkpoint == (picked ?: fallback) } ?: ordered.first()
    data.readOnlyReason?.takeIf { it.isNotBlank() }?.let { OutcomeNotice(it) }
    SegmentedChoice(
        label = "Follow-up",
        options = ordered.map { SelectOption(it.checkpoint, it.label) },
        selectedValue = selected.checkpoint,
    ) { next -> if (dirty) asking = next else picked = next }
    OutcomeHeading(selected, today)
    key(selected.id) {
        OutcomeEditor(repository, ready, selected, onMessage, onError, { dirty = it }, onReload) { next ->
            if (dirty) asking = next else picked = next
        }
    }
    OutcomeReportSections(data.fromReport, selected.checkpoint)
    asking?.let { next ->
        OutcomeDiscardDialog(onDiscard = { asking = null; dirty = false; picked = next }, onKeep = { asking = null })
    }
}

@Composable
private fun OutcomeNotice(text: String) {
    Text(
        text,
        color = MaterialTheme.colorScheme.onSurface,
        style = MaterialTheme.typography.bodyMedium,
        modifier = Modifier
            .fillMaxWidth()
            .background(MaterialTheme.field.surface100, RoundedCornerShape(12.dp))
            .padding(horizontal = 16.dp, vertical = 12.dp),
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun OutcomeHeading(followUp: DwOutcomeFollowUpDto, today: LocalDate) {
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
    ) {
        dwOutcomeDayText(followUp.dueOn)?.let {
            Text("Due $it", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
        }
        OutcomeStandingChip(dwOutcomeStanding(followUp, today))
        dwOutcomeRecordedLine(followUp)?.let { OutcomeHint(it) }
    }
}

@Composable
private fun OutcomeStandingChip(standing: DwOutcomeStanding) {
    val (ink, ground) = when (standing) {
        DwOutcomeStanding.OVERDUE -> MaterialTheme.field.onWarningContainer to MaterialTheme.field.warningContainer
        DwOutcomeStanding.RECORDED -> MaterialTheme.field.onSuccessContainer to MaterialTheme.field.successContainer
        else -> MaterialTheme.colorScheme.onSurface to MaterialTheme.field.surface200
    }
    Text(
        standing.label,
        color = ink,
        style = MaterialTheme.typography.bodySmall,
        fontWeight = FontWeight.Medium,
        modifier = Modifier
            .background(ground, RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 4.dp),
    )
}

@Composable
private fun OutcomeDiscardDialog(onDiscard: () -> Unit, onKeep: () -> Unit) {
    AlertDialog(
        onDismissRequest = onKeep,
        title = { Text("Discard your changes?") },
        text = { Text("This follow-up has changes that aren't saved.") },
        confirmButton = {
            TextButton(onClick = onDiscard) { Text("Discard", color = MaterialTheme.colorScheme.error) }
        },
        dismissButton = { TextButton(onClick = onKeep) { Text("Keep editing") } },
    )
}

@Composable
private fun OutcomeEditor(
    repository: WorkshopRepository,
    ready: OutcomesLoad.Ready,
    followUp: DwOutcomeFollowUpDto,
    onMessage: (String) -> Unit,
    onError: (String) -> Unit,
    onDirtyChange: (Boolean) -> Unit,
    onReload: () -> Unit,
    onOpenCheckpoint: (String) -> Unit,
) {
    val data = ready.data
    val appContext = LocalContext.current.applicationContext
    val scope = rememberCoroutineScope()
    val canEdit = data.canRecord && ready.cachedNote == null
    val seed = remember(data.followUps, followUp) { dwOutcomeSeedSource(data.followUps, followUp) }
    val form = rememberSaveable(saver = outcomeFormSaver(followUp, data.prototypeOptions)) {
        OutcomeFormState(seed ?: followUp, followUp.notes, data.prototypeOptions, followUp.events)
    }
    var saving by remember { mutableStateOf<String?>(null) }
    var problem by remember { mutableStateOf<String?>(null) }
    var conflict by remember { mutableStateOf<OutcomeConflict?>(null) }
    var resolving by remember { mutableStateOf<String?>(null) }
    val dirty by remember(form) { derivedStateOf { form.dirty() } }
    LaunchedEffect(dirty) { onDirtyChange(dirty) }
    fun send(status: String, version: Int) {
        problem = null
        saving = status
        scope.launch {
            when (val outcome = sendOutcome(appContext, repository, ready.remoteId, followUp.checkpoint, form.request(status, version))) {
                OutcomeSaved.Done -> {
                    form.markSaved()
                    trackAction(ScreenAction.SAVE)
                    onDirtyChange(false)
                    onMessage(DW_OUTCOMES_SAVED)
                    onReload()
                }
                is OutcomeSaved.Stale -> conflict = OutcomeConflict(status, outcome.message)
                is OutcomeSaved.Refused -> problem = outcome.message
            }
            saving = null
        }
    }
    fun save(status: String) {
        form.problem()?.let { problem = it; return }
        send(status, followUp.version)
    }
    fun resolve(action: String, apply: (DwOutcomesDto, DwOutcomeFollowUpDto) -> Unit) {
        resolving = action
        scope.launch {
            freshFollowUp(appContext, ready.remoteId, followUp.checkpoint).fold(
                onSuccess = { (fresh, current) -> conflict = null; apply(fresh, current) },
                onFailure = { error -> onError(outcomesFailure(repository, error, DW_OUTCOMES_LOAD_FAILED)) },
            )
            resolving = null
        }
    }
    fun loadSaved() = resolve(OUTCOME_LOAD_SAVED) { fresh, current ->
        form.load(dwOutcomeSeedSource(fresh.followUps, current) ?: current, current.notes, fresh.prototypeOptions, current.events)
        onDirtyChange(false)
        onReload()
    }
    fun saveMine() {
        val pending = conflict ?: return
        form.problem()?.let { problem = it; return }
        resolve(OUTCOME_SAVE_MINE) { _, current -> send(pending.status, current.version) }
    }
    RegisterUnsavedGuard(dirty = canEdit && dirty, draft = null) { save(DW_OUTCOME_RECORDED) }
    val enabled = canEdit && saving == null && resolving == null
    if (seed != null && data.canRecord) OutcomeHint(dwOutcomeSeedHint(seed))
    val earlier = remember(data.followUps, followUp) { dwOutcomeEarlierEvents(data.followUps, followUp) }
    OutcomeFields(form, ready, enabled, earlier, onOpenCheckpoint.takeIf { canEdit })
    OutcomePhotos(repository, ready, followUp, canEdit)
    problem?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
    val pending = conflict
    when {
        pending != null && canEdit -> OutcomeConflictPanel(pending.message, resolving ?: saving?.let { OUTCOME_SAVE_MINE }, ::loadSaved, ::saveMine)
        canEdit -> OutcomeActions(saving, ::save)
    }
}

private const val OUTCOME_LOAD_SAVED = "load"
private const val OUTCOME_SAVE_MINE = "mine"

@Composable
private fun OutcomeConflictPanel(message: String, busy: String?, onLoad: () -> Unit, onSaveMine: () -> Unit) {
    Column(
        verticalArrangement = Arrangement.spacedBy(12.dp),
        modifier = Modifier
            .fillMaxWidth()
            .background(MaterialTheme.field.warningContainer, RoundedCornerShape(12.dp))
            .padding(horizontal = 16.dp, vertical = 12.dp),
    ) {
        Text(message, color = MaterialTheme.field.onWarningContainer, style = MaterialTheme.typography.bodyMedium)
        ActionRow {
            OutlinedButton(onClick = onLoad, enabled = busy == null) {
                OutcomeButtonLabel("Load the saved version", busy = busy == OUTCOME_LOAD_SAVED)
            }
            Button(onClick = onSaveMine, enabled = busy == null) {
                OutcomeButtonLabel("Save mine over it", busy = busy == OUTCOME_SAVE_MINE)
            }
        }
    }
}

@Composable
private fun OutcomeFields(
    form: OutcomeFormState,
    ready: OutcomesLoad.Ready,
    enabled: Boolean,
    earlier: List<DwOutcomeFollowUpDto>,
    onOpenCheckpoint: ((String) -> Unit)?,
) {
    OutcomeAdoptionSection(form, enabled)
    OutcomeProductionSection(form, enabled)
    OutcomeEventsSection(form, enabled, earlier, onOpenCheckpoint)
    OutcomeIncomeSection(form, ready.data.artisanOptions, enabled)
    OutcomeNotesSection(form, enabled)
}

@Composable
private fun OutcomeActions(saving: String?, onSave: (String) -> Unit) {
    ActionRow {
        OutlinedButton(onClick = { onSave(DW_OUTCOME_UNREACHABLE) }, enabled = saving == null) {
            OutcomeButtonLabel("Couldn't reach them", busy = saving == DW_OUTCOME_UNREACHABLE)
        }
        Button(onClick = { onSave(DW_OUTCOME_RECORDED) }, enabled = saving == null) {
            OutcomeButtonLabel("Save outcomes", busy = saving == DW_OUTCOME_RECORDED)
        }
    }
}

@Composable
fun OutcomeButtonLabel(label: String, busy: Boolean) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        if (busy) FieldCircularProgressIndicator(modifier = Modifier.size(16.dp))
        Text(label)
    }
}

@Composable
private fun OutcomeReportSections(rows: List<DwOutcomeReportRowDto>, checkpoint: String) {
    val here = rows.filter { it.checkpoint == checkpoint }
    val other = rows.filter { it.checkpoint == null }
    if (here.isNotEmpty()) OutcomeSection("Recorded in the report") { OutcomeReportList(here) }
    if (other.isNotEmpty()) OutcomeSection("Other follow-ups in the report") { OutcomeReportList(other) }
}

@Composable
private fun OutcomeReportList(rows: List<DwOutcomeReportRowDto>) {
    rows.forEach { row ->
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(dwOutcomeReportLine(row), color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
            dwOutcomeDayText(row.followUpDate)?.let { OutcomeHint(it) }
        }
    }
}

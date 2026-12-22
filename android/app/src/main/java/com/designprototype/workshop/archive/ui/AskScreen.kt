package com.designprototype.workshop.archive.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.archive.data.ArchiveRepository
import com.designprototype.workshop.archive.data.ArchiveScope
import com.designprototype.workshop.archive.data.ArchiveScopeKind
import com.designprototype.workshop.questionnaire.ui.SegmentedChoice
import com.designprototype.workshop.ui.SelectOption
import kotlinx.coroutines.launch

@Composable
fun AskScreen(
    onOpen: (String) -> Unit,
    onError: (String) -> Unit,
    onUnavailable: () -> Unit,
    modifier: Modifier = Modifier,
) {
    ArchiveGate(onUnavailable = onUnavailable, modifier = modifier) {
        AskHome(onOpen = onOpen, onError = onError, modifier = modifier)
    }
}

@Composable
private fun AskHome(
    onOpen: (String) -> Unit,
    onError: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val context = LocalContext.current
    val repository = remember(context) { ArchiveRepository.get(context) }
    val feed = remember(repository) { ArchiveFeed(repository, scopeKind = null, scopeId = null) }
    val coroutines = rememberCoroutineScope()
    var target by rememberSaveable { mutableStateOf(ArchiveScopeKind.ALL) }
    var chosen by remember { mutableStateOf<List<SelectOption>>(emptyList()) }
    var notice by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(feed) { feed.load() }
    val scope = when {
        target != ArchiveScopeKind.INTERVIEWS -> ArchiveScope(kind = ArchiveScopeKind.ALL)
        chosen.isEmpty() -> null
        else -> ArchiveScope(kind = ArchiveScopeKind.INTERVIEWS, ids = chosen.map { it.value })
    }
    Column(
        modifier = modifier.fillMaxWidth().testTag("ask.screen"),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        SegmentedChoice(
            label = ArchiveCopy.SCOPE,
            options = listOf(
                SelectOption(ArchiveScopeKind.ALL, ArchiveCopy.EVERYTHING),
                SelectOption(ArchiveScopeKind.INTERVIEWS, ArchiveCopy.INTERVIEWS),
            ),
            selectedValue = target,
            modifier = Modifier.testTag("ask.target"),
        ) { target = it }
        if (target == ArchiveScopeKind.INTERVIEWS) {
            InterviewChooser(chosen = chosen, onChange = { chosen = it })
        }
        AskQuestionForm(
            repository = repository,
            scope = scope,
            draftKey = "ask",
            onAsked = { answer ->
                notice = null
                onOpen(answer.id)
            },
            onStillWorking = {
                notice = ArchiveCopy.STILL_WORKING
                coroutines.launch { feed.load() }
            },
            onError = {
                notice = null
                onError(it)
            },
        )
        notice?.let { ArchiveNotice(it) }
        ArchiveFeedList(feed = feed, onOpen = onOpen)
    }
}

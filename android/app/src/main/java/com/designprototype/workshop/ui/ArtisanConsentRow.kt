package com.designprototype.workshop.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.data.ArtisanConsentAnswer
import com.designprototype.workshop.data.ArtisanConsentCopy
import com.designprototype.workshop.data.ArtisanConsentDto
import com.designprototype.workshop.data.WorkshopRepository
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.userMessage
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.OffsetDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

internal fun artisanConsentDate(recordedAt: String?): String? {
    val raw = recordedAt?.takeIf { it.isNotBlank() } ?: return null
    val day = attempt { OffsetDateTime.parse(raw).toLocalDate() }.getOrNull()
        ?: attempt { LocalDate.parse(raw.take(10)) }.getOrNull()
        ?: return null
    return day.format(DateTimeFormatter.ofPattern("d MMM yyyy", Locale.ENGLISH))
}

@Stable
class ArtisanConsentChoice {
    var on by mutableStateOf(true)
        private set
    var touched by mutableStateOf(false)
        private set

    fun choose(next: Boolean) {
        on = next
        touched = true
    }

    fun consents(): List<ArtisanConsentAnswer> = listOf(ArtisanConsentCopy.createAnswer(on, touched))

    fun draftFields(): Map<String, String> = mapOf(DRAFT_ON to on.toString(), DRAFT_TOUCHED to touched.toString())

    fun restoreDraft(values: Map<String, String>) {
        val restoredOn = values[DRAFT_ON]?.toBooleanStrictOrNull() ?: return
        on = restoredOn
        touched = !restoredOn || values[DRAFT_TOUCHED] == "true"
    }

    private companion object {
        const val DRAFT_ON = "consentOn"
        const val DRAFT_TOUCHED = "consentTouched"
    }
}

@Composable
fun ArtisanConsentCreateRow(choice: ArtisanConsentChoice) {
    val answer = ArtisanConsentCopy.createAnswer(choice.on, choice.touched)
    AppToggle(
        label = ArtisanConsentCopy.LABEL,
        description = ArtisanConsentCopy.DESCRIPTION,
        status = ArtisanConsentCopy.status(ArtisanConsentDto(state = answer.state, basis = answer.basis), null),
        checked = choice.on,
        onCheckedChange = choice::choose,
    )
}

@Composable
fun ArtisanConsentRow(repository: WorkshopRepository, artisanId: String) {
    val scope = rememberCoroutineScope()
    var consent by remember(artisanId) { mutableStateOf<ArtisanConsentDto?>(null) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(artisanId) {
        try {
            consent = repository.artisanConsent(artisanId)
        } catch (e: CancellationException) {
            throw e
        } catch (_: Exception) {
            error = ArtisanConsentCopy.LOAD_FAILED
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        consent?.let { current ->
            AppToggle(
                label = ArtisanConsentCopy.LABEL,
                description = ArtisanConsentCopy.DESCRIPTION,
                status = ArtisanConsentCopy.status(current, artisanConsentDate(current.recordedAt)),
                checked = ArtisanConsentCopy.granted(current),
                busy = busy,
                onCheckedChange = { next ->
                    busy = true
                    error = null
                    scope.launch {
                        try {
                            consent = repository.recordArtisanConsent(artisanId, next)
                        } catch (e: CancellationException) {
                            throw e
                        } catch (e: Exception) {
                            error = e.userMessage(ArtisanConsentCopy.SAVE_FAILED)
                        } finally {
                            busy = false
                        }
                    }
                },
            )
        }
        error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
    }
}

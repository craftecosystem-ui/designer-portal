package com.designprototype.workshop.data

import java.math.BigDecimal
import java.math.RoundingMode
import java.text.NumberFormat
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlinx.serialization.json.JsonPrimitive

const val DW_OUTCOME_DUE = "DUE"
const val DW_OUTCOME_RECORDED = "RECORDED"
const val DW_OUTCOME_UNREACHABLE = "UNREACHABLE"
const val DW_OUTCOME_EXHIBITION = "EXHIBITION"
const val DW_OUTCOME_FAIR = "FAIR"
const val DW_OUTCOME_MONTH_3 = "MONTH_3"

const val DW_OUTCOMES_TITLE = "Outcomes"
const val DW_OUTCOMES_SUBTITLE = "What came of the workshop at 3, 6 and 12 months."
const val DW_OUTCOMES_EMPTY_TITLE = "No follow-ups yet"
const val DW_OUTCOMES_NO_CLOSE_DATE = "Add the workshop's end date to plan its follow-ups."
const val DW_OUTCOMES_SAVED = "Outcomes saved."
const val DW_OUTCOMES_LOADING = "Loading outcomes…"
const val DW_OUTCOMES_LOAD_FAILED = "The outcomes didn't load."
const val DW_OUTCOMES_SAVE_FAILED = "The outcomes weren't saved. Try again."
const val DW_OUTCOMES_PHOTOS_FAILED = "The photos didn't upload."
const val DW_OUTCOMES_OFFLINE = "You're offline. Outcomes need a connection."
const val DW_OUTCOMES_LOCAL_ONLY = "Outcomes are recorded here once the workshop has been uploaded."

const val DW_OUTCOME_OVERDUE_AFTER_DAYS = 14L
const val DW_OUTCOME_PHOTOS_PER_FILING = 40

private val CHECKPOINT_ORDER = listOf("MONTH_3", "MONTH_6", "MONTH_12")
private val CHECKPOINT_MONTHS = listOf(3, 6, 12)
private val SHORT_DAY = DateTimeFormatter.ofPattern("d MMM yyyy", Locale.ENGLISH)

enum class DwOutcomeStanding(val label: String) {
    UPCOMING("Upcoming"),
    DUE("Due"),
    OVERDUE("Overdue"),
    RECORDED("Recorded"),
    UNREACHABLE("Couldn't reach"),
}

fun dwOutcomeDay(iso: String?): LocalDate? =
    iso?.trim()?.take(10)?.takeIf { it.length == 10 }?.let { attempt { LocalDate.parse(it) }.getOrNull() }

fun dwOutcomeDayText(iso: String?): String? = dwOutcomeDay(iso)?.format(SHORT_DAY)

fun dwOutcomeOrdered(followUps: List<DwOutcomeFollowUpDto>): List<DwOutcomeFollowUpDto> =
    followUps.sortedBy { CHECKPOINT_ORDER.indexOf(it.checkpoint).let { i -> if (i < 0) CHECKPOINT_ORDER.size else i } }

fun dwOutcomeStanding(followUp: DwOutcomeFollowUpDto, today: LocalDate): DwOutcomeStanding {
    if (followUp.status == DW_OUTCOME_RECORDED) return DwOutcomeStanding.RECORDED
    if (followUp.status == DW_OUTCOME_UNREACHABLE) return DwOutcomeStanding.UNREACHABLE
    val due = dwOutcomeDay(followUp.dueOn) ?: return DwOutcomeStanding.UPCOMING
    return when {
        due.isAfter(today) -> DwOutcomeStanding.UPCOMING
        due.plusDays(DW_OUTCOME_OVERDUE_AFTER_DAYS).isBefore(today) -> DwOutcomeStanding.OVERDUE
        else -> DwOutcomeStanding.DUE
    }
}

fun dwOutcomeDefaultCheckpoint(followUps: List<DwOutcomeFollowUpDto>, today: LocalDate): String {
    val ordered = dwOutcomeOrdered(followUps)
    val open = ordered.filter { it.status == DW_OUTCOME_DUE }
    return open.firstOrNull { dwOutcomeStanding(it, today) != DwOutcomeStanding.UPCOMING }?.checkpoint
        ?: open.firstOrNull()?.checkpoint
        ?: ordered.firstOrNull()?.checkpoint
        ?: DW_OUTCOME_MONTH_3
}

fun dwOutcomeSeedSource(followUps: List<DwOutcomeFollowUpDto>, selected: DwOutcomeFollowUpDto): DwOutcomeFollowUpDto? {
    if (selected.recordedAt != null) return null
    val ordered = dwOutcomeOrdered(followUps)
    val index = ordered.indexOfFirst { it.id == selected.id }
    if (index <= 0) return null
    return ordered.take(index).lastOrNull { it.status == DW_OUTCOME_RECORDED }
}

fun dwOutcomeEarlierEvents(followUps: List<DwOutcomeFollowUpDto>, selected: DwOutcomeFollowUpDto): List<DwOutcomeFollowUpDto> {
    val ordered = dwOutcomeOrdered(followUps)
    val index = ordered.indexOfFirst { it.id == selected.id }
    if (index <= 0) return emptyList()
    return ordered.take(index).filter { it.status == DW_OUTCOME_RECORDED && it.events.isNotEmpty() }
}

fun dwOutcomeEventLine(event: DwOutcomeEventDto): String = listOfNotNull(
    if (event.kind == DW_OUTCOME_FAIR) "Fair" else "Exhibition",
    listOfNotNull(event.name.ifBlank { null }, event.place?.ifBlank { null }).joinToString(", ").ifBlank { null },
    dwOutcomeDayText(event.startsOn),
).joinToString(" · ")

fun dwOutcomeSeedHint(source: DwOutcomeFollowUpDto): String {
    val months = CHECKPOINT_ORDER.indexOf(source.checkpoint).takeIf { it >= 0 }?.let { CHECKPOINT_MONTHS[it] }
    val label = months?.let { "$it-month" } ?: source.label
    return "Filled from the $label record."
}

fun dwOutcomeRecordedLine(followUp: DwOutcomeFollowUpDto): String? {
    val day = dwOutcomeDayText(followUp.recordedAt) ?: return null
    val who = followUp.recordedByName?.takeIf { it.isNotBlank() }
    return if (who != null) "Recorded by $who on $day" else "Recorded on $day"
}

fun dwOutcomeRupees(amount: String?): String {
    val raw = amount?.trim().orEmpty()
    if (raw.isEmpty()) return ""
    val value = attempt { BigDecimal(raw) }.getOrNull() ?: return raw
    val format = NumberFormat.getNumberInstance(Locale.forLanguageTag("en-IN")).apply {
        minimumFractionDigits = 2
        maximumFractionDigits = 2
    }
    return "₹" + format.format(value.setScale(2, RoundingMode.HALF_UP))
}

private fun shown(value: JsonPrimitive?): String? =
    value?.content?.takeIf { it.isNotBlank() && it != "null" }

fun dwOutcomeReportLine(row: DwOutcomeReportRowDto): String =
    listOfNotNull(
        row.product.ifBlank { "A product" },
        row.adoptionLabel.takeIf { it.isNotBlank() },
        shown(row.unitsProduced)?.let { "$it made" },
        shown(row.unitsSold)?.let { "$it sold" },
        dwOutcomeRupees(row.revenue).takeIf { it.isNotBlank() },
        shown(row.ordersReceived)?.let { "$it orders" },
    ).joinToString(" · ")

fun dwRupeeTyped(raw: String): String? {
    val text = raw.trim().replace(",", "")
    if (text.isEmpty()) return ""
    if (!text.all { it.isDigit() || it == '.' }) return null
    if (text.count { it == '.' } > 1) return null
    val whole = text.substringBefore('.')
    val fraction = if ('.' in text) text.substringAfter('.') else ""
    if (whole.length > 12 || fraction.length > 2) return null
    return text
}

fun dwRupeeForWire(typed: String): String? {
    val text = typed.trim().trimEnd('.')
    if (text.isEmpty()) return null
    return attempt { BigDecimal(text).setScale(2, RoundingMode.UNNECESSARY).toPlainString() }.getOrNull()
}

fun dwCountTyped(raw: String): String? {
    val text = raw.trim()
    if (text.isEmpty()) return ""
    return text.takeIf { it.length <= 8 && it.all(Char::isDigit) }
}

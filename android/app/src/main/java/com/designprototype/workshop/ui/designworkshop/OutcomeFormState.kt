package com.designprototype.workshop.ui.designworkshop

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.Saver
import androidx.compose.runtime.setValue
import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.DW_OUTCOME_EXHIBITION
import com.designprototype.workshop.data.DW_OUTCOME_RECORDED
import com.designprototype.workshop.data.DwOutcomeEventDto
import com.designprototype.workshop.data.DwOutcomeEventInput
import com.designprototype.workshop.data.DwOutcomeFollowUpDto
import com.designprototype.workshop.data.DwOutcomeIncomeDto
import com.designprototype.workshop.data.DwOutcomeIncomeInput
import com.designprototype.workshop.data.DwOutcomePrototypeDto
import com.designprototype.workshop.data.DwOutcomePrototypeInput
import com.designprototype.workshop.data.DwOutcomePrototypeOptionDto
import com.designprototype.workshop.data.DwOutcomeSaveRequest
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwOutcomeDay
import com.designprototype.workshop.data.dwRupeeForWire
import java.util.UUID

@Immutable
data class OutcomePrototypeRow(
    val key: String,
    val stageEntryId: String?,
    val code: String,
    val name: String,
    val adopted: Boolean,
    val unitsMade: String,
) {
    val label: String get() = listOf(code, name).filter { it.isNotBlank() }.joinToString(" · ")
}

@Immutable
data class OutcomeEventRow(
    val key: String,
    val kind: String = DW_OUTCOME_EXHIBITION,
    val name: String = "",
    val place: String = "",
    val startsOn: String = "",
    val endsOn: String = "",
    val ordersCount: String = "",
    val salesValue: String = "",
)

@Immutable
data class OutcomeIncomeRow(
    val key: String,
    val artisanId: String? = null,
    val artisanName: String = "",
    val before: String = "",
    val now: String = "",
    val note: String = "",
)

private fun newRowKey(): String = UUID.randomUUID().toString()

private fun prototypeRows(
    source: DwOutcomeFollowUpDto?,
    options: List<DwOutcomePrototypeOptionDto>,
): List<OutcomePrototypeRow> {
    val saved = source?.prototypes.orEmpty()
    val listed = options.map { option ->
        val match = saved.firstOrNull { it.stageEntryId == option.stageEntryId }
        OutcomePrototypeRow(
            key = option.stageEntryId,
            stageEntryId = option.stageEntryId,
            code = option.code,
            name = match?.name?.takeIf { it.isNotBlank() } ?: option.name.ifBlank { option.code },
            adopted = match?.adopted == true,
            unitsMade = match?.unitsMade?.toString().orEmpty(),
        )
    }
    val known = options.map { it.stageEntryId }.toSet()
    val others = saved.filter { it.stageEntryId == null || it.stageEntryId !in known }.map { kept ->
        OutcomePrototypeRow(
            key = kept.id ?: newRowKey(),
            stageEntryId = kept.stageEntryId,
            code = "",
            name = kept.name,
            adopted = kept.adopted,
            unitsMade = kept.unitsMade?.toString().orEmpty(),
        )
    }
    return listed + others
}

private fun eventRow(event: DwOutcomeEventDto) = OutcomeEventRow(
    key = event.id ?: newRowKey(),
    kind = event.kind,
    name = event.name,
    place = event.place.orEmpty(),
    startsOn = event.startsOn.orEmpty(),
    endsOn = event.endsOn.orEmpty(),
    ordersCount = event.ordersCount?.toString().orEmpty(),
    salesValue = event.salesValue.orEmpty(),
)

private fun incomeRow(income: DwOutcomeIncomeDto) = OutcomeIncomeRow(
    key = income.id ?: newRowKey(),
    artisanId = income.artisanId,
    artisanName = income.artisanName,
    before = income.monthlyIncomeBefore.orEmpty(),
    now = income.monthlyIncomeNow.orEmpty(),
    note = income.note.orEmpty(),
)

@Stable
class OutcomeFormState(
    source: DwOutcomeFollowUpDto,
    savedNotes: String?,
    options: List<DwOutcomePrototypeOptionDto>,
    ownEvents: List<DwOutcomeEventDto> = source.events,
) {
    var prototypeAdopted by mutableStateOf(false)
    val prototypes = mutableStateListOf<OutcomePrototypeRow>()
    var unitsMade by mutableStateOf("")
    var ordersCount by mutableStateOf("")
    var ordersValue by mutableStateOf("")
    val events = mutableStateListOf<OutcomeEventRow>()
    val incomes = mutableStateListOf<OutcomeIncomeRow>()
    var notes by mutableStateOf("")
    private var baseline by mutableStateOf(DwOutcomeSaveRequest(version = 0, status = DW_OUTCOME_RECORDED))

    init {
        load(source, savedNotes, options, ownEvents)
    }

    fun load(
        source: DwOutcomeFollowUpDto,
        savedNotes: String?,
        options: List<DwOutcomePrototypeOptionDto>,
        ownEvents: List<DwOutcomeEventDto> = source.events,
    ) {
        prototypeAdopted = source.prototypeAdopted == true
        prototypes.clear()
        prototypes.addAll(prototypeRows(source, options))
        unitsMade = source.unitsMade?.toString().orEmpty()
        ordersCount = source.ordersCount?.toString().orEmpty()
        ordersValue = source.ordersValue.orEmpty()
        events.clear()
        events.addAll(ownEvents.map(::eventRow))
        incomes.clear()
        incomes.addAll(source.incomes.map(::incomeRow))
        notes = savedNotes.orEmpty()
        markSaved()
    }

    fun markSaved() {
        baseline = request(DW_OUTCOME_RECORDED, 0)
    }

    fun dirty(): Boolean = request(DW_OUTCOME_RECORDED, 0) != baseline

    fun addEvent() {
        events.add(OutcomeEventRow(key = newRowKey()))
    }

    fun addIncome() {
        incomes.add(OutcomeIncomeRow(key = newRowKey()))
    }

    fun problem(): String? {
        if (events.any { it.name.isBlank() }) return "Name every exhibition and fair."
        val backwards = events.any { row ->
            val starts = dwOutcomeDay(row.startsOn)
            val ends = dwOutcomeDay(row.endsOn)
            starts != null && ends != null && ends.isBefore(starts)
        }
        if (backwards) return "An event cannot end before it starts."
        if (incomes.any { it.artisanName.isBlank() }) return "Choose an artisan on every income row."
        return null
    }

    fun request(status: String, version: Int): DwOutcomeSaveRequest {
        val recorded = prototypes.filter { it.adopted || it.unitsMade.isNotBlank() || it.stageEntryId == null }
        return DwOutcomeSaveRequest(
            version = version,
            status = status,
            prototypeAdopted = prototypeAdopted || recorded.any { it.adopted },
            prototypes = recorded.map { row ->
                DwOutcomePrototypeInput(
                    stageEntryId = row.stageEntryId,
                    name = row.name.trim(),
                    adopted = row.adopted,
                    unitsMade = row.unitsMade.toIntOrNull(),
                )
            },
            unitsMade = unitsMade.toIntOrNull(),
            ordersCount = ordersCount.toIntOrNull(),
            ordersValue = dwRupeeForWire(ordersValue),
            events = events.map { row ->
                DwOutcomeEventInput(
                    kind = row.kind,
                    name = row.name.trim(),
                    place = row.place.trim().ifBlank { null },
                    startsOn = row.startsOn.ifBlank { null },
                    endsOn = row.endsOn.ifBlank { null },
                    ordersCount = row.ordersCount.toIntOrNull(),
                    salesValue = dwRupeeForWire(row.salesValue),
                )
            },
            incomes = incomes.map { row ->
                DwOutcomeIncomeInput(
                    artisanId = row.artisanId,
                    artisanName = row.artisanName.trim(),
                    monthlyIncomeBefore = dwRupeeForWire(row.before),
                    monthlyIncomeNow = dwRupeeForWire(row.now),
                    note = row.note.trim().ifBlank { null },
                )
            },
            notes = notes.trim().ifBlank { null },
        )
    }

    fun snapshot(base: DwOutcomeFollowUpDto): DwOutcomeFollowUpDto = base.copy(
        prototypeAdopted = prototypeAdopted,
        unitsMade = unitsMade.toIntOrNull(),
        ordersCount = ordersCount.toIntOrNull(),
        ordersValue = ordersValue,
        notes = notes,
        prototypes = prototypes.map { row ->
            DwOutcomePrototypeDto(stageEntryId = row.stageEntryId, name = row.name, adopted = row.adopted, unitsMade = row.unitsMade.toIntOrNull())
        },
        events = events.map { row ->
            DwOutcomeEventDto(
                id = row.key,
                kind = row.kind,
                name = row.name,
                place = row.place,
                startsOn = row.startsOn,
                endsOn = row.endsOn,
                ordersCount = row.ordersCount.toIntOrNull(),
                salesValue = row.salesValue,
            )
        },
        incomes = incomes.map { row ->
            DwOutcomeIncomeDto(
                id = row.key,
                artisanId = row.artisanId,
                artisanName = row.artisanName,
                monthlyIncomeBefore = row.before,
                monthlyIncomeNow = row.now,
                note = row.note,
            )
        },
    )
}

fun outcomeFormSaver(
    base: DwOutcomeFollowUpDto,
    options: List<DwOutcomePrototypeOptionDto>,
): Saver<OutcomeFormState, String> = Saver(
    save = { form -> ApiClient.json.encodeToString(DwOutcomeFollowUpDto.serializer(), form.snapshot(base)) },
    restore = { text ->
        attempt { ApiClient.json.decodeFromString(DwOutcomeFollowUpDto.serializer(), text) }.getOrNull()
            ?.let { kept -> OutcomeFormState(kept, kept.notes, options) }
    },
)

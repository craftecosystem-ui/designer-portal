package com.designprototype.workshop.ui.designworkshop

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.ElevatedCard
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.designprototype.workshop.data.DW_OUTCOME_EXHIBITION
import com.designprototype.workshop.data.DW_OUTCOME_FAIR
import com.designprototype.workshop.data.DwOutcomeArtisanOptionDto
import com.designprototype.workshop.data.DwOutcomeFollowUpDto
import com.designprototype.workshop.data.dwCountTyped
import com.designprototype.workshop.data.dwOutcomeDayText
import com.designprototype.workshop.data.dwOutcomeEventLine
import com.designprototype.workshop.data.dwRupeeTyped
import com.designprototype.workshop.questionnaire.ui.SegmentedChoice
import com.designprototype.workshop.ui.ActionRow
import com.designprototype.workshop.ui.AppToggle
import com.designprototype.workshop.ui.CalendarField
import com.designprototype.workshop.ui.SearchableSelectField
import com.designprototype.workshop.ui.SelectCreateAction
import com.designprototype.workshop.ui.SelectOption
import com.designprototype.workshop.ui.Text
import com.designprototype.workshop.ui.field
import com.designprototype.workshop.ui.fromIsoLocalDate
import com.designprototype.workshop.ui.toIsoLocalDate

private const val TYPED_ARTISAN = "typed:"
private const val NONE_RECORDED = "None recorded."
private const val NONE_SINCE = "None since then."
private val EVENT_KINDS = listOf(SelectOption(DW_OUTCOME_EXHIBITION, "Exhibition"), SelectOption(DW_OUTCOME_FAIR, "Fair"))

@Composable
fun OutcomeSection(title: String, content: @Composable () -> Unit) {
    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(
                title,
                display = true,
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.semantics { heading() },
            )
            content()
        }
    }
}

@Composable
fun OutcomeHint(text: String) {
    Text(text, color = MaterialTheme.field.muted, style = MaterialTheme.typography.bodySmall)
}

@Composable
private fun FieldPair(first: @Composable (Modifier) -> Unit, second: @Composable (Modifier) -> Unit) {
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        if (maxWidth >= 600.dp) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.Top) {
                first(Modifier.weight(1f))
                second(Modifier.weight(1f))
            }
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                first(Modifier.fillMaxWidth())
                second(Modifier.fillMaxWidth())
            }
        }
    }
}

@Composable
fun RupeeField(label: String, value: String, onValueChange: (String) -> Unit, enabled: Boolean, modifier: Modifier = Modifier) {
    OutlinedTextField(
        value = value,
        onValueChange = { raw -> dwRupeeTyped(raw)?.let(onValueChange) },
        label = { Text(label) },
        prefix = { Text("₹") },
        singleLine = true,
        enabled = enabled,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
fun CountField(label: String, value: String, onValueChange: (String) -> Unit, enabled: Boolean, modifier: Modifier = Modifier) {
    OutlinedTextField(
        value = value,
        onValueChange = { raw -> dwCountTyped(raw)?.let(onValueChange) },
        label = { Text(label) },
        singleLine = true,
        enabled = enabled,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
private fun PlainField(
    label: String,
    value: String,
    onValueChange: (String) -> Unit,
    enabled: Boolean,
    modifier: Modifier = Modifier,
    lines: Int = 1,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label) },
        singleLine = lines == 1,
        minLines = lines,
        enabled = enabled,
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
private fun OutcomeDateField(
    label: String,
    iso: String,
    onChange: (String) -> Unit,
    enabled: Boolean,
    modifier: Modifier,
    earliest: String? = null,
) {
    if (enabled) {
        CalendarField(
            label = label,
            value = fromIsoLocalDate(iso),
            onValueChange = { onChange(toIsoLocalDate(it)) },
            modifier = modifier,
            minimum = fromIsoLocalDate(earliest),
        )
    } else {
        PlainField(label, dwOutcomeDayText(iso).orEmpty(), {}, false, modifier)
    }
}

@Composable
private fun AddRowButton(label: String, onClick: () -> Unit) {
    ActionRow {
        OutlinedButton(onClick = onClick) { Text(label) }
    }
}

@Composable
private fun RemoveRowButton(onClick: () -> Unit) {
    ActionRow {
        TextButton(onClick = onClick) { Text("Remove") }
    }
}

@Composable
fun OutcomeAdoptionSection(form: OutcomeFormState, enabled: Boolean) {
    OutcomeSection("Adoption") {
        AppToggle(
            label = "A prototype was adopted",
            checked = form.prototypeAdopted,
            onCheckedChange = { form.prototypeAdopted = it },
            enabled = enabled,
        )
        if (form.prototypes.isEmpty()) OutcomeHint("No prototypes in the report yet.")
        form.prototypes.forEachIndexed { index, row ->
            key(row.key) {
                HorizontalDivider(color = MaterialTheme.field.hairline)
                Text(row.label, color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
                FieldPair(
                    first = { m ->
                        AppToggle(
                            label = "Adopted",
                            checked = row.adopted,
                            onCheckedChange = { form.prototypes[index] = row.copy(adopted = it) },
                            enabled = enabled,
                            modifier = m,
                        )
                    },
                    second = { m ->
                        CountField("Units made", row.unitsMade, { form.prototypes[index] = row.copy(unitsMade = it) }, enabled, m)
                    },
                )
            }
        }
    }
}

@Composable
fun OutcomeProductionSection(form: OutcomeFormState, enabled: Boolean) {
    OutcomeSection("Production and orders") {
        CountField("Units made since the workshop", form.unitsMade, { form.unitsMade = it }, enabled)
        FieldPair(
            first = { m -> CountField("Orders since the workshop", form.ordersCount, { form.ordersCount = it }, enabled, m) },
            second = { m -> RupeeField("Order value since the workshop", form.ordersValue, { form.ordersValue = it }, enabled, m) },
        )
    }
}

@Composable
fun OutcomeEventsSection(
    form: OutcomeFormState,
    enabled: Boolean,
    earlier: List<DwOutcomeFollowUpDto>,
    onOpenCheckpoint: ((String) -> Unit)?,
) {
    OutcomeSection("Exhibitions and fairs") {
        earlier.forEach { past -> OutcomeEarlierEvents(past, onOpenCheckpoint) }
        if (form.events.isEmpty()) OutcomeHint(if (earlier.isEmpty()) NONE_RECORDED else NONE_SINCE)
        form.events.forEachIndexed { index, row ->
            key(row.key) {
                HorizontalDivider(color = MaterialTheme.field.hairline)
                OutcomeEventRowFields(
                    row = row,
                    enabled = enabled,
                    onChange = { form.events[index] = it },
                    onRemove = { form.events.removeAt(index) },
                )
            }
        }
        if (enabled) AddRowButton("Add an exhibition or fair", form::addEvent)
    }
}

@Composable
private fun OutcomeEarlierEvents(past: DwOutcomeFollowUpDto, onOpenCheckpoint: ((String) -> Unit)?) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "Recorded at ${past.label}",
                color = MaterialTheme.field.muted,
                style = MaterialTheme.typography.labelMedium,
                modifier = Modifier.weight(1f),
            )
            onOpenCheckpoint?.let { open -> TextButton(onClick = { open(past.checkpoint) }) { Text("Edit") } }
        }
        past.events.forEach { event ->
            Text(dwOutcomeEventLine(event), color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun OutcomeEventRowFields(row: OutcomeEventRow, enabled: Boolean, onChange: (OutcomeEventRow) -> Unit, onRemove: () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        SegmentedChoice(label = "Kind", options = EVENT_KINDS, selectedValue = row.kind, enabled = enabled) { onChange(row.copy(kind = it)) }
        FieldPair(
            first = { m -> PlainField("Name", row.name, { onChange(row.copy(name = it)) }, enabled, m) },
            second = { m -> PlainField("Place", row.place, { onChange(row.copy(place = it)) }, enabled, m) },
        )
        FieldPair(
            first = { m -> OutcomeDateField("Starts", row.startsOn, { onChange(row.copy(startsOn = it)) }, enabled, m) },
            second = { m -> OutcomeDateField("Ends", row.endsOn, { onChange(row.copy(endsOn = it)) }, enabled, m, row.startsOn) },
        )
        FieldPair(
            first = { m -> CountField("Orders", row.ordersCount, { onChange(row.copy(ordersCount = it)) }, enabled, m) },
            second = { m -> RupeeField("Sales", row.salesValue, { onChange(row.copy(salesValue = it)) }, enabled, m) },
        )
        if (enabled) RemoveRowButton(onRemove)
    }
}

@Composable
fun OutcomeIncomeSection(form: OutcomeFormState, options: List<DwOutcomeArtisanOptionDto>, enabled: Boolean) {
    OutcomeSection("Artisan income") {
        if (form.incomes.isEmpty()) OutcomeHint(NONE_RECORDED)
        form.incomes.forEachIndexed { index, row ->
            key(row.key) {
                HorizontalDivider(color = MaterialTheme.field.hairline)
                OutcomeIncomeRowFields(
                    row = row,
                    options = options,
                    enabled = enabled,
                    onChange = { form.incomes[index] = it },
                    onRemove = { form.incomes.removeAt(index) },
                )
            }
        }
        if (enabled) AddRowButton("Add an artisan", form::addIncome)
    }
}

@Composable
private fun OutcomeIncomeRowFields(
    row: OutcomeIncomeRow,
    options: List<DwOutcomeArtisanOptionDto>,
    enabled: Boolean,
    onChange: (OutcomeIncomeRow) -> Unit,
    onRemove: () -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        FieldPair(
            first = { m -> ArtisanPick(row, options, enabled, m) { id, name -> onChange(row.copy(artisanId = id, artisanName = name)) } },
            second = { m -> PlainField("Note", row.note, { onChange(row.copy(note = it)) }, enabled, m) },
        )
        FieldPair(
            first = { m -> RupeeField("Monthly income before the workshop", row.before, { onChange(row.copy(before = it)) }, enabled, m) },
            second = { m -> RupeeField("Monthly income now", row.now, { onChange(row.copy(now = it)) }, enabled, m) },
        )
        if (enabled) RemoveRowButton(onRemove)
    }
}

private fun artisanValue(artisanId: String?, name: String): String =
    artisanId ?: if (name.isBlank()) "" else TYPED_ARTISAN + name

@Composable
private fun ArtisanPick(
    row: OutcomeIncomeRow,
    options: List<DwOutcomeArtisanOptionDto>,
    enabled: Boolean,
    modifier: Modifier,
    onPick: (artisanId: String?, artisanName: String) -> Unit,
) {
    val current = artisanValue(row.artisanId, row.artisanName)
    val choices = remember(options, current, row.artisanName) {
        val listed = options.map { SelectOption(artisanValue(it.artisanId, it.artisanName), it.artisanName) }
        if (current.isEmpty() || listed.any { it.value == current }) listed else listed + SelectOption(current, row.artisanName)
    }
    SearchableSelectField(
        label = "Artisan",
        options = choices,
        selectedValue = current,
        modifier = modifier,
        placeholder = "Choose an artisan",
        includeNone = false,
        enabled = enabled,
        searchable = true,
        createAction = SelectCreateAction(
            label = { term -> term.trim().takeIf { it.isNotEmpty() }?.let { "Use “$it”" } },
            onClick = { term -> onPick(null, term.trim()) },
        ),
    ) { picked ->
        val name = choices.firstOrNull { it.value == picked }?.label.orEmpty()
        if (picked.startsWith(TYPED_ARTISAN)) onPick(null, name) else onPick(picked.ifBlank { null }, name)
    }
}

@Composable
fun OutcomeNotesSection(form: OutcomeFormState, enabled: Boolean) {
    OutcomeSection("Notes") {
        PlainField("Notes", form.notes, { if (it.length <= 4000) form.notes = it }, enabled, lines = 4)
    }
}

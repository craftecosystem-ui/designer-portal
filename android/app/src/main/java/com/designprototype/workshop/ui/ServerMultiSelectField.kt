package com.designprototype.workshop.ui

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

@Composable
fun ServerMultiSelectField(
    label: String,
    known: List<SelectOption>,
    rows: List<SelectOption>,
    selected: Set<String>,
    loading: Boolean,
    onQuery: (String) -> Unit,
    modifier: Modifier = Modifier,
    emptyMessage: String = "No options available.",
    onSelectedChange: (Set<String>) -> Unit,
) {
    SearchableMultiSelectField(
        label = label,
        options = (rows + known).distinctBy { it.value },
        selected = selected,
        modifier = modifier,
        placeholder = label,
        emptyMessage = if (loading) "Loading…" else emptyMessage,
        searchable = true,
        onQueryChange = onQuery,
        onSelectedChange = onSelectedChange,
    )
}

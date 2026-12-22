package com.designprototype.workshop.analytics

import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect

@Composable
fun TrackScreen(name: String?) {
    DisposableEffect(name) {
        val key = name?.let { ScreenTracker.enter(it) }
        onDispose { key?.let { ScreenTracker.leave(it) } }
    }
}

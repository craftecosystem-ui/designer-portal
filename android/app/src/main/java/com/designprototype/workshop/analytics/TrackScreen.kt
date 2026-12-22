package com.designprototype.workshop.analytics

import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect

@Composable
fun TrackScreen(screen: ScreenId?) {
    DisposableEffect(screen) {
        val key = screen?.let { ScreenTracker.enter(it) }
        onDispose { key?.let { ScreenTracker.leave(it) } }
    }
}

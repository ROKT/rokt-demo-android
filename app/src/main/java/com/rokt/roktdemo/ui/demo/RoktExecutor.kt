package com.rokt.roktdemo.ui.demo

import com.rokt.roktsdk.Rokt
import com.rokt.roktsdk.RoktEvent
import com.rokt.roktsdk.Widget
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch
import timber.log.Timber
import java.lang.ref.WeakReference

object RoktExecutor {
    fun executeRokt(
        viewName: String,
        attributes: HashMap<String, String>?,
        placeholders: HashMap<String, WeakReference<Widget>>?,
        scope: CoroutineScope,
        onPlacementFailure: () -> Unit = {},
    ) {
        // Attribute values can carry a scanned preview's product ids, so only the keys are logged.
        val attributeKeys = attributes?.keys?.sorted()
        Timber.d("Calling Execute with identifier $viewName, attribute keys $attributeKeys and placeholders ${placeholders?.keys}")
        scope.launch {
            Rokt
                .selectPlacements(
                    identifier = viewName,
                    attributes = attributes ?: emptyMap(),
                    placeholders = placeholders,
                ).collect { event ->
                    Timber.d("Rokt event: $event for identifier $viewName")
                    if (event is RoktEvent.PlacementFailure) {
                        onPlacementFailure()
                    }
                }
        }
    }
}

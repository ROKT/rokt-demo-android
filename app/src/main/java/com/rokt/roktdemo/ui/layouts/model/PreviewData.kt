package com.rokt.roktdemo.ui.layouts.model

import com.google.gson.JsonElement

data class PreviewData(
    val tagId: String,
    val previewId: String,
    val versionId: String,
    val creativeIds: List<String>,
    val language: String?,
    val layoutVariantIds: List<String>?,
    // The products of each slot, in creativeIds order (empty for a slot with none). Absent from
    // a QR code with no products, and from older ones. Kept as raw JSON and read leniently
    // (`catalogItemsFor`), so a malformed entry never fails the scan.
    val catalogItems: JsonElement? = null,
)

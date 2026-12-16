package com.rokt.roktdemo.ui.layouts.model

import com.google.gson.annotations.SerializedName

data class DemoModeConfig(
    val layouts: List<DemoLayoutConfig>,
)

data class DemoLayoutConfig(
    val layoutId: String,
    val versionId: String,
    val targetElementSelector: String,
    val slots: List<DemoLayoutSlotConfig>,
)

data class DemoLayoutSlotConfig(
    val layoutVariantId: String,
    val creativeId: String,
    // snake_case: the API accepts camelCase for the id fields only. Left out when null.
    @SerializedName("catalog_items")
    val catalogItems: List<DemoCatalogItem>? = null,
)

/**
 * A real catalog product for a slot, as the QR code names it: the variant (`item_id`), its
 * product (`group_id`) and the catalog source (`copy.sourceSupplierId`). The API looks the
 * product up by these, so the preview shows its own title, price and images.
 */
data class DemoCatalogItem(
    @SerializedName("item_id")
    val itemId: String?,
    @SerializedName("group_id")
    val groupId: String?,
    val copy: Map<String, String>?,
)

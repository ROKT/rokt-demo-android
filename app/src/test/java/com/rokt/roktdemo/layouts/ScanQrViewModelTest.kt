package com.rokt.roktdemo.layouts

import com.google.common.truth.Truth
import com.google.gson.JsonParser
import com.rokt.roktdemo.CoroutineTestRule
import com.rokt.roktdemo.runBlockingTest
import com.rokt.roktdemo.ui.demo.RoktExecutor
import com.rokt.roktdemo.ui.layouts.ScanQrViewModel
import io.mockk.every
import io.mockk.mockk
import kotlinx.coroutines.ExperimentalCoroutinesApi
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.JUnit4

@ExperimentalCoroutinesApi
@RunWith(JUnit4::class)
class ScanQrViewModelTest {
    @get:Rule
    val coroutineTestRule = CoroutineTestRule()

    private val failureCallbacks = mutableListOf<() -> Unit>()
    private val sentAttributes = mutableListOf<Map<String, String>>()

    private val roktExecutor: RoktExecutor =
        mockk {
            every { executeRokt(any(), any(), any(), any(), any()) } answers {
                sentAttributes.add(arg(1))
                failureCallbacks.add(arg(4))
            }
        }

    private val previewData =
        """{"tagId":"tag","previewId":"preview","versionId":"version","creativeIds":["creative"],""" +
            """"language":"en","layoutVariantIds":["variant"]}"""

    @Test
    fun `a placement failure keeps the scanner and flags the preview as failed`() {
        coroutineTestRule.runBlockingTest {
            val viewModel = ScanQrViewModel(roktExecutor)
            viewModel.qrCodeScanned(previewData, null)
            viewModel.executePreview(null)

            failureCallbacks.last().invoke()

            Truth.assertThat(viewModel.state.value.hasError).isFalse()
            Truth
                .assertThat(
                    viewModel.state.value.data
                        ?.previewFailed,
                ).isTrue()
            Truth
                .assertThat(
                    viewModel.state.value.data
                        ?.scannedData,
                ).isNotNull()
        }
    }

    @Test
    fun `a scan with products sends them as each slot's catalog_items`() {
        coroutineTestRule.runBlockingTest {
            val withProducts =
                """{"tagId":"tag","previewId":"preview","versionId":"version",""" +
                    """"creativeIds":["c1","c2"],"language":"en","layoutVariantIds":["variant"],""" +
                    """"catalogItems":[[{"item_id":"v1","group_id":"p1",""" +
                    """"copy":{"sourceSupplierId":"shop"}}],[]]}"""
            val viewModel = ScanQrViewModel(roktExecutor)
            viewModel.qrCodeScanned(withProducts, null)
            viewModel.executePreview(null)

            val slots =
                JsonParser
                    .parseString(sentAttributes.last()["demo_config"])
                    .asJsonObject["layouts"]
                    .asJsonArray[0]
                    .asJsonObject["slots"]
                    .asJsonArray
            val first = slots[0].asJsonObject["catalog_items"].asJsonArray[0].asJsonObject
            Truth.assertThat(first["item_id"].asString).isEqualTo("v1")
            Truth.assertThat(first["group_id"].asString).isEqualTo("p1")
            Truth
                .assertThat(first["copy"].asJsonObject["sourceSupplierId"].asString)
                .isEqualTo("shop")
            Truth.assertThat(slots[1].asJsonObject.has("catalog_items")).isFalse()
        }
    }

    @Test
    fun `malformed products never fail the scan`() {
        coroutineTestRule.runBlockingTest {
            val malformed =
                """{"tagId":"tag","previewId":"preview","versionId":"version",""" +
                    """"creativeIds":["c1","c2","c3"],"language":"en","layoutVariantIds":["variant"],""" +
                    """"catalogItems":[[null,{"item_id":" ","group_id":"p0"},""" +
                    """{"item_id":{"x":1},"group_id":"p1"},""" +
                    """{"item_id":"v2","group_id":"p2","copy":{"sourceSupplierId":{"x":1}}}],null,"oops"]}"""
            val viewModel = ScanQrViewModel(roktExecutor)
            viewModel.qrCodeScanned(malformed, null)
            viewModel.executePreview(null)

            Truth.assertThat(viewModel.state.value.hasError).isFalse()
            val slots =
                JsonParser
                    .parseString(sentAttributes.last()["demo_config"])
                    .asJsonObject["layouts"]
                    .asJsonArray[0]
                    .asJsonObject["slots"]
                    .asJsonArray
            val first = slots[0].asJsonObject["catalog_items"].asJsonArray
            Truth.assertThat(first.size()).isEqualTo(1)
            Truth.assertThat(first[0].asJsonObject["item_id"].asString).isEqualTo("v2")
            Truth.assertThat(first[0].asJsonObject.has("copy")).isFalse()
            Truth.assertThat(slots[1].asJsonObject.has("catalog_items")).isFalse()
            Truth.assertThat(slots[2].asJsonObject.has("catalog_items")).isFalse()
        }
    }

    @Test
    fun `a scan without products sends no catalog_items`() {
        coroutineTestRule.runBlockingTest {
            val viewModel = ScanQrViewModel(roktExecutor)
            viewModel.qrCodeScanned(previewData, null)
            viewModel.executePreview(null)

            Truth.assertThat(sentAttributes.last()["demo_config"]).doesNotContain("catalog_items")
        }
    }

    @Test
    fun `a failure from an earlier scan is ignored after a newer scan`() {
        coroutineTestRule.runBlockingTest {
            val viewModel = ScanQrViewModel(roktExecutor)
            viewModel.qrCodeScanned(previewData, null)
            viewModel.executePreview(null)
            val staleFailure = failureCallbacks.last()

            viewModel.qrCodeScanned(previewData, null)
            staleFailure.invoke()

            Truth
                .assertThat(
                    viewModel.state.value.data
                        ?.previewFailed,
                ).isFalse()
        }
    }
}

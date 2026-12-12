package com.designprototype.workshop.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.requiredWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.designprototype.workshop.ArtisanAadhaarField
import java.io.File
import java.time.LocalDate
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MaskedFieldsUiTest {
    @get:Rule
    val compose = createComposeRule()

    private fun shows(text: String) = SemanticsMatcher.expectValue(SemanticsProperties.EditableText, AnnotatedString(text))

    private fun obfuscated(hidden: Boolean) = SemanticsMatcher.expectValue(SemanticsProperties.IsPasswordObfuscated, hidden)

    @Test
    fun thePasswordStaysHiddenUntilTheToggleShowsIt() {
        var password by mutableStateOf("")
        compose.setContent {
            DesignWorkshopTheme(darkTheme = false) {
                var revealed by remember { mutableStateOf(false) }
                PasswordField(
                    value = password, onValueChange = { password = it }, revealed = revealed,
                    label = { Text("Password") },
                    trailingIcon = { PasswordRevealIcon(revealed = revealed, onToggle = { revealed = !revealed }) }
                )
            }
        }
        val field = compose.onNode(SemanticsMatcher.keyIsDefined(SemanticsProperties.IsPasswordObfuscated))
        field.performTextInput("s3cret!")
        compose.waitForIdle()
        assertEquals("s3cret!", password)
        field.assert(obfuscated(true))
        compose.onNodeWithContentDescription("Show password").performClick()
        field.assert(obfuscated(false))
        field.assert(shows("s3cret!"))
        compose.onNodeWithContentDescription("Hide password").performClick()
        field.assert(obfuscated(true))
        assertEquals("s3cret!", password)
    }

    private fun capture(name: String) {
        val bitmap = compose.onNodeWithTag("masked.frame").captureToImage().asAndroidBitmap()
        val root = File(InstrumentationRegistry.getInstrumentation().targetContext.getExternalFilesDir(null), "design-fidelity/AndroidMaskedFields")
        root.mkdirs()
        File(root, "impl-android-$name.png").outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    @Test
    fun theFilledFieldsInLightAndDarkAtPhoneAndTabletWidths() {
        var dark by mutableStateOf(false)
        var widthDp by mutableIntStateOf(390)
        compose.setContent {
            DesignWorkshopTheme(darkTheme = dark) {
                Column(
                    Modifier.requiredWidth(widthDp.dp).background(MaterialTheme.colorScheme.background).padding(16.dp).testTag("masked.frame"),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    FieldDateField(label = "Date of birth", value = LocalDate.of(1990, 8, 15), onValueChange = {})
                    FieldDateField(label = "Date of visit", value = null, onValueChange = {})
                    ArtisanAadhaarField(
                        value = "123456789012", error = null, warning = null, required = true,
                        focusRequester = remember { FocusRequester() }, onValueChange = {}
                    )
                    PasswordField(
                        value = "s3cret!", onValueChange = {}, revealed = false, label = { Text("Password") },
                        trailingIcon = { PasswordRevealIcon(revealed = false, onToggle = {}) }
                    )
                    PasswordField(
                        value = "s3cret!", onValueChange = {}, revealed = true, label = { Text("Password") },
                        trailingIcon = { PasswordRevealIcon(revealed = true, onToggle = {}) }
                    )
                    OtpCodeField(value = "1234", onValueChange = {}, label = "6-digit code")
                    OtpCodeField(value = "123456", onValueChange = {}, label = "6-digit code")
                }
            }
        }
        compose.waitForIdle()
        capture("phone")
        dark = true
        compose.waitForIdle()
        capture("phone-dark")
        widthDp = 840
        compose.waitForIdle()
        capture("tablet-dark")
        dark = false
        compose.waitForIdle()
        capture("tablet")
    }
}

package com.designprototype.workshop.workshopsetup.portal

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState
import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.LocationRequest
import com.designprototype.workshop.data.TokenStore
import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.data.WorkshopRepository
import com.designprototype.workshop.ui.FieldPermissions
import com.designprototype.workshop.ui.LocationFieldsSection
import com.designprototype.workshop.ui.LocationSubject
import com.designprototype.workshop.ui.StatedPlace
import com.designprototype.workshop.workshopsetup.data.WorkshopSetupApi

private val VISIT_LOCATION_SUBJECT: LocationSubject = LocationSubject(
    heading = "Visit location",
    subtitle = "Where the visit happens. Drop a pin; state and district are required.",
    label = "the visit",
    possessive = "the visit's",
    pinLabel = "Visit pin",
)

object WorkshopSetupPortal {
    @Volatile
    private var service: WorkshopSetupApi? = null

    fun mayOpen(user: UserDto?): Boolean =
        user != null && FieldPermissions.rank(user.role) >= FieldPermissions.RANK_MINISTRY_ADMIN

    fun api(context: Context): WorkshopSetupApi {
        service?.let { return it }
        return synchronized(this) {
            service ?: ApiClient.retrofit(TokenStore(context.applicationContext))
                .create(WorkshopSetupApi::class.java)
                .also { service = it }
        }
    }
}

@Composable
fun WorkshopSetupPlaceStep(
    repository: WorkshopRepository,
    location: LocationRequest?,
    kept: MutableState<StatedPlace>,
    onChange: (LocationRequest?) -> Unit,
    showError: Boolean,
    onMessage: (String) -> Unit,
) {
    LocationFieldsSection(
        repository = repository,
        value = location,
        onChange = onChange,
        required = true,
        isEdit = true,
        showRequirementError = showError,
        subject = VISIT_LOCATION_SUBJECT,
        kept = kept::value,
        onMessage = onMessage,
    )
}

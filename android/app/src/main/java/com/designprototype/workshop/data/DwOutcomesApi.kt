package com.designprototype.workshop.data

import android.content.Context
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonPrimitive
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path

const val DW_OUTCOME_MEDIA_LINK = "dwOutcome"

@Serializable
data class DwOutcomePrototypeDto(
    val id: String? = null,
    val stageEntryId: String? = null,
    val name: String = "",
    val adopted: Boolean = false,
    val unitsMade: Int? = null,
)

@Serializable
data class DwOutcomeEventDto(
    val id: String? = null,
    val kind: String = DW_OUTCOME_EXHIBITION,
    val name: String = "",
    val place: String? = null,
    val startsOn: String? = null,
    val endsOn: String? = null,
    val ordersCount: Int? = null,
    val salesValue: String? = null,
)

@Serializable
data class DwOutcomeIncomeDto(
    val id: String? = null,
    val artisanId: String? = null,
    val artisanName: String = "",
    val monthlyIncomeBefore: String? = null,
    val monthlyIncomeNow: String? = null,
    val note: String? = null,
)

@Serializable
data class DwOutcomeFollowUpDto(
    val id: String,
    val checkpoint: String,
    val label: String = "",
    val dueOn: String? = null,
    val status: String = DW_OUTCOME_DUE,
    val prototypeAdopted: Boolean? = null,
    val unitsMade: Int? = null,
    val ordersCount: Int? = null,
    val ordersValue: String? = null,
    val notes: String? = null,
    val recordedAt: String? = null,
    val recordedByName: String? = null,
    val remindedAt: String? = null,
    val reminderCount: Int = 0,
    val version: Int = 0,
    val prototypes: List<DwOutcomePrototypeDto> = emptyList(),
    val events: List<DwOutcomeEventDto> = emptyList(),
    val incomes: List<DwOutcomeIncomeDto> = emptyList(),
)

@Serializable
data class DwOutcomeReportRowDto(
    val product: String = "",
    val interval: String = "",
    val intervalLabel: String = "",
    val checkpoint: String? = null,
    val followUpDate: String? = null,
    val adoptionStatus: String = "",
    val adoptionLabel: String = "",
    val unitsProduced: JsonPrimitive? = null,
    val unitsSold: JsonPrimitive? = null,
    val revenue: String? = null,
    val ordersReceived: JsonPrimitive? = null,
)

@Serializable
data class DwOutcomePrototypeOptionDto(
    val stageEntryId: String,
    val code: String = "",
    val name: String = "",
)

@Serializable
data class DwOutcomeArtisanOptionDto(
    val artisanId: String? = null,
    val artisanName: String = "",
)

@Serializable
data class DwOutcomesDto(
    val workshopId: String = "",
    val workshopTitle: String = "",
    val closesOn: String? = null,
    val followUps: List<DwOutcomeFollowUpDto> = emptyList(),
    val fromReport: List<DwOutcomeReportRowDto> = emptyList(),
    val prototypeOptions: List<DwOutcomePrototypeOptionDto> = emptyList(),
    val artisanOptions: List<DwOutcomeArtisanOptionDto> = emptyList(),
    val canRecord: Boolean = false,
    val readOnlyReason: String? = null,
)

@Serializable
data class DwOutcomePrototypeInput(
    val stageEntryId: String? = null,
    val name: String,
    val adopted: Boolean,
    val unitsMade: Int? = null,
)

@Serializable
data class DwOutcomeEventInput(
    val kind: String,
    val name: String,
    val place: String? = null,
    val startsOn: String? = null,
    val endsOn: String? = null,
    val ordersCount: Int? = null,
    val salesValue: String? = null,
)

@Serializable
data class DwOutcomeIncomeInput(
    val artisanId: String? = null,
    val artisanName: String,
    val monthlyIncomeBefore: String? = null,
    val monthlyIncomeNow: String? = null,
    val note: String? = null,
)

@Serializable
data class DwOutcomeSaveRequest(
    val version: Int,
    val status: String,
    val prototypeAdopted: Boolean? = null,
    val prototypes: List<DwOutcomePrototypeInput> = emptyList(),
    val unitsMade: Int? = null,
    val ordersCount: Int? = null,
    val ordersValue: String? = null,
    val events: List<DwOutcomeEventInput> = emptyList(),
    val incomes: List<DwOutcomeIncomeInput> = emptyList(),
    val notes: String? = null,
)

@Serializable
data class DwOutcomePhotosRequest(val mediaIds: List<String>)

@Serializable
data class DwOutcomePhotosFiledDto(val followUpId: String = "", val filed: Int = 0)

interface DwOutcomesApi {
    @GET("design-workshops/{id}/outcomes")
    suspend fun outcomes(@Path("id") workshopId: String): DwOutcomesDto

    @PUT("design-workshops/{id}/outcomes/{checkpoint}")
    suspend fun saveOutcome(
        @Path("id") workshopId: String,
        @Path("checkpoint") checkpoint: String,
        @Body body: DwOutcomeSaveRequest,
    ): DwOutcomeFollowUpDto

    @POST("design-workshops/{id}/outcomes/{checkpoint}/photos")
    suspend fun fileOutcomePhotos(
        @Path("id") workshopId: String,
        @Path("checkpoint") checkpoint: String,
        @Body body: DwOutcomePhotosRequest,
    ): DwOutcomePhotosFiledDto
}

object DwOutcomesClient {
    @Volatile
    private var service: DwOutcomesApi? = null

    fun of(context: Context): DwOutcomesApi {
        service?.let { return it }
        return synchronized(this) {
            service ?: ApiClient.retrofit(TokenStore(context.applicationContext))
                .create(DwOutcomesApi::class.java)
                .also { service = it }
        }
    }
}

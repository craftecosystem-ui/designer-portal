package com.designprototype.workshop.data

import android.content.Context
import com.designprototype.workshop.ui.DwInductionQueue

class OutboxSyncJobService : DrainJobService() {

    override suspend fun drain(app: Context): Int? = drainOutbox(app)

    companion object {
        suspend fun drainOutbox(app: Context): Int? {
            val tokens = TokenStore(app)
            if (tokens.getToken().isNullOrBlank() || tokens.getUser() == null) return null
            val repository = WorkshopRepository(ApiClient.create(tokens), tokens)
            val _ = attempt { repository.syncOutbox(app) }
            val _ = attempt { com.designprototype.workshop.transcript.portal.TranscriptPortal.repository(app)?.drain() }
            if (!com.designprototype.workshop.ui.mustChangePasswordBlocks(tokens.getUser())) {
                val _ = attempt { DwInductionQueue.flush(app) }
                val _ = attempt { repository.syncNotifications(app) }
            }
            val waiting = attempt { repository.outboxCounts(app).waiting }.getOrDefault(0)
            val takes = attempt {
                com.designprototype.workshop.questionnaire.data.QuestionnaireV2.get(app).let { v2 -> v2.outbox.waiting(v2.meId()) }
            }.getOrDefault(0)
            val workshops = if (WorkshopSyncEngine.owesAnotherPass) 1 else 0
            return waiting + takes + workshops
        }
    }
}

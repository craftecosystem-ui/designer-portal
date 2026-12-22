CREATE TYPE "DwOutcomeCheckpoint" AS ENUM ('MONTH_3', 'MONTH_6', 'MONTH_12');

CREATE TYPE "DwOutcomeStatus" AS ENUM ('DUE', 'RECORDED', 'UNREACHABLE');

CREATE TYPE "DwOutcomeEventKind" AS ENUM ('EXHIBITION', 'FAIR');

CREATE TABLE IF NOT EXISTS "DwOutcomeFollowUp" (
    "id" TEXT NOT NULL,
    "designWorkshopId" TEXT NOT NULL,
    "checkpoint" "DwOutcomeCheckpoint" NOT NULL,
    "dueOn" DATE NOT NULL,
    "status" "DwOutcomeStatus" NOT NULL DEFAULT 'DUE',
    "prototypeAdopted" BOOLEAN,
    "unitsMade" INTEGER,
    "ordersCount" INTEGER,
    "ordersValue" DECIMAL(14,2),
    "notes" TEXT,
    "recordedById" TEXT,
    "recordedAt" TIMESTAMP(3),
    "remindedAt" TIMESTAMP(3),
    "reminderCount" INTEGER NOT NULL DEFAULT 0,
    "version" INTEGER NOT NULL DEFAULT 0,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "DwOutcomeFollowUp_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "DwOutcomePrototype" (
    "id" TEXT NOT NULL,
    "followUpId" TEXT NOT NULL,
    "stageEntryId" TEXT,
    "name" TEXT NOT NULL,
    "adopted" BOOLEAN NOT NULL,
    "unitsMade" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "DwOutcomePrototype_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "DwOutcomeEvent" (
    "id" TEXT NOT NULL,
    "followUpId" TEXT NOT NULL,
    "kind" "DwOutcomeEventKind" NOT NULL,
    "name" TEXT NOT NULL,
    "place" TEXT,
    "startsOn" DATE,
    "endsOn" DATE,
    "ordersCount" INTEGER,
    "salesValue" DECIMAL(14,2),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "DwOutcomeEvent_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "DwOutcomeIncome" (
    "id" TEXT NOT NULL,
    "followUpId" TEXT NOT NULL,
    "artisanId" TEXT,
    "artisanName" TEXT NOT NULL,
    "monthlyIncomeBefore" DECIMAL(12,2),
    "monthlyIncomeNow" DECIMAL(12,2),
    "note" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "DwOutcomeIncome_pkey" PRIMARY KEY ("id")
);

CREATE INDEX IF NOT EXISTS "DwOutcomeFollowUp_status_dueOn_idx" ON "DwOutcomeFollowUp"("status", "dueOn");

CREATE INDEX IF NOT EXISTS "DwOutcomeFollowUp_recordedById_idx" ON "DwOutcomeFollowUp"("recordedById");

CREATE INDEX IF NOT EXISTS "DwOutcomePrototype_stageEntryId_idx" ON "DwOutcomePrototype"("stageEntryId");

CREATE INDEX IF NOT EXISTS "DwOutcomeEvent_followUpId_idx" ON "DwOutcomeEvent"("followUpId");

CREATE INDEX IF NOT EXISTS "DwOutcomeIncome_artisanId_idx" ON "DwOutcomeIncome"("artisanId");

CREATE UNIQUE INDEX IF NOT EXISTS "DwOutcomeFollowUp_designWorkshopId_checkpoint_key" ON "DwOutcomeFollowUp"("designWorkshopId", "checkpoint");

CREATE UNIQUE INDEX IF NOT EXISTS "DwOutcomePrototype_followUpId_stageEntryId_key" ON "DwOutcomePrototype"("followUpId", "stageEntryId");

CREATE UNIQUE INDEX IF NOT EXISTS "DwOutcomeIncome_followUpId_artisanId_key" ON "DwOutcomeIncome"("followUpId", "artisanId");

ALTER TABLE "DwOutcomeFollowUp" ADD CONSTRAINT "DwOutcomeFollowUp_designWorkshopId_fkey" FOREIGN KEY ("designWorkshopId") REFERENCES "DesignWorkshop"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "DwOutcomeFollowUp" ADD CONSTRAINT "DwOutcomeFollowUp_recordedById_fkey" FOREIGN KEY ("recordedById") REFERENCES "User"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "DwOutcomePrototype" ADD CONSTRAINT "DwOutcomePrototype_followUpId_fkey" FOREIGN KEY ("followUpId") REFERENCES "DwOutcomeFollowUp"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "DwOutcomePrototype" ADD CONSTRAINT "DwOutcomePrototype_stageEntryId_fkey" FOREIGN KEY ("stageEntryId") REFERENCES "DwStageEntry"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "DwOutcomeEvent" ADD CONSTRAINT "DwOutcomeEvent_followUpId_fkey" FOREIGN KEY ("followUpId") REFERENCES "DwOutcomeFollowUp"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "DwOutcomeIncome" ADD CONSTRAINT "DwOutcomeIncome_followUpId_fkey" FOREIGN KEY ("followUpId") REFERENCES "DwOutcomeFollowUp"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "DwOutcomeIncome" ADD CONSTRAINT "DwOutcomeIncome_artisanId_fkey" FOREIGN KEY ("artisanId") REFERENCES "Artisan"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "DwOutcomeFollowUp" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "DwOutcomePrototype" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "DwOutcomeEvent" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "DwOutcomeIncome" ENABLE ROW LEVEL SECURITY;

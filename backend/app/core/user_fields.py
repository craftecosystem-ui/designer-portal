SECRET_USER_FIELDS: tuple[str, ...] = (
    "passwordHash",
    "passwordIssuerKnown",
    "twoFactorSecret",
    "twoFactorPendingSecret",
    "twoFactorPendingSince",
    "twoFactorRecoveryCodes",
    "twoFactorLastStep",
    "twoFactorFailedAttempts",
    "twoFactorFailureWindowStartedAt",
    "twoFactorLockedUntil",
    "twoFactorLockouts",
    "twoFactorRecoveryFailedAttempts",
    "twoFactorRecoveryWindowStartedAt",
    "twoFactorRecoveryLockedUntil",
    "twoFactorRecoveryLockouts",
)

USAGE_CONSENT_FIELDS: tuple[str, ...] = (
    "usageConsent",
    "usageConsentAt",
    "usageConsentBasis",
    "usageConsentVersion",
    "usageConsentDecisions",
)

EMBEDDED_USER_FIELDS: frozenset[str] = frozenset({"id", "name", "email", "role"})

EMBEDDED_USER_MARKER = "authProvider"

HAS_PASSWORD_KEY = "hasPassword"

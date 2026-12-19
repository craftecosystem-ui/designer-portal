package com.designprototype.workshop.data

import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import java.io.File
import java.security.MessageDigest

const val DW_UPDATE_DOWNLOAD_RETRY_MESSAGE =
    "Couldn't download the update. Check your connection and try again."

const val DW_UPDATE_REFUSED_MESSAGE =
    "This update could not be verified, so it was not installed."

internal fun dwApkSizeMismatch(expectedBytes: Long?, actualBytes: Long): Boolean =
    expectedBytes == null || expectedBytes <= 0L || expectedBytes != actualBytes

internal fun dwApkDigestMismatch(expectedSha256: String?, actualSha256: String): Boolean =
    expectedSha256.isNullOrBlank() || !expectedSha256.trim().equals(actualSha256, ignoreCase = true)

internal fun dwRequireWholeApk(file: File, expectedBytes: Long?, expectedSha256: String?): File {
    val intact = !dwApkSizeMismatch(expectedBytes, file.length()) &&
        !dwApkDigestMismatch(expectedSha256, dwSha256OfFile(file))
    if (intact) return file
    val _ = attempt { file.delete() }
    throw IllegalStateException(DW_UPDATE_DOWNLOAD_RETRY_MESSAGE)
}

internal fun dwUpdateMatchesInstalled(
    archivePackage: String?,
    archiveVersionCode: Long,
    archiveCertDigests: Set<String>,
    installedPackage: String,
    installedVersionCode: Long,
    installedCertDigests: Set<String>,
): Boolean =
    archivePackage == installedPackage &&
        archiveVersionCode > installedVersionCode &&
        archiveCertDigests.isNotEmpty() &&
        archiveCertDigests == installedCertDigests

@Suppress("DEPRECATION")
internal fun certDigests(info: PackageInfo?): Set<String> {
    val current = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) info?.signingInfo?.apkContentsSigners else null
    val signers = current?.takeIf { it.isNotEmpty() } ?: info?.signatures?.takeIf { it.isNotEmpty() } ?: return emptySet()
    return signers.map { sig ->
        MessageDigest.getInstance("SHA-256").digest(sig.toByteArray()).joinToString("") { "%02x".format(it) }
    }.toSet()
}

@Suppress("DEPRECATION")
private fun versionCodeOf(info: PackageInfo): Long =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) info.longVersionCode else info.versionCode.toLong()

@Suppress("DEPRECATION")
internal val SIGNING_FLAG =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) PackageManager.GET_SIGNING_CERTIFICATES or PackageManager.GET_SIGNATURES
    else PackageManager.GET_SIGNATURES

internal fun dwRequireOwnSignedApk(context: Context, apk: File) {
    val archive = context.packageManager.getPackageArchiveInfo(apk.path, SIGNING_FLAG)
    val installed = context.packageManager.getPackageInfo(context.packageName, SIGNING_FLAG)
    val ok = archive != null &&
        dwUpdateMatchesInstalled(
            archivePackage = archive.packageName,
            archiveVersionCode = versionCodeOf(archive),
            archiveCertDigests = certDigests(archive),
            installedPackage = installed.packageName,
            installedVersionCode = versionCodeOf(installed),
            installedCertDigests = certDigests(installed),
        )
    if (ok) return
    val _ = attempt { apk.delete() }
    throw IllegalStateException(DW_UPDATE_REFUSED_MESSAGE)
}

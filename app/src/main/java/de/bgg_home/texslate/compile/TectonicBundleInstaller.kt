// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Thomas Bugge

package de.bgg_home.texslate.compile

import android.content.Context
import java.io.File
import java.io.IOException
import java.security.MessageDigest

internal object TectonicBundleInstaller {
    private const val BUNDLE_ASSET = "tectonic-bundle.zip"
    private const val CHECKSUM_ASSET = "tectonic-bundle.sha256"

    @Synchronized
    @Throws(IOException::class)
    fun ensureInstalled(context: Context): File? {
        if (context.assets.list("")?.contains(BUNDLE_ASSET) != true) return null

        val expectedHash = context.assets.open(CHECKSUM_ASSET).bufferedReader().use {
            it.readText().trim()
        }
        if (!expectedHash.matches(Regex("[0-9a-f]{64}"))) {
            throw IOException("Invalid bundled TeX package checksum")
        }

        val destination = File(context.filesDir, BUNDLE_ASSET)
        val checksum = File(context.filesDir, CHECKSUM_ASSET)
        if (destination.isFile && checksum.isFile && checksum.readText().trim() == expectedHash) {
            return destination
        }

        val temporary = File(context.filesDir, "$BUNDLE_ASSET.tmp")
        try {
            context.assets.open(BUNDLE_ASSET).use { input ->
                temporary.outputStream().buffered().use { output -> input.copyTo(output) }
            }
            if (sha256(temporary) != expectedHash) {
                throw IOException("Bundled TeX package checksum mismatch")
            }
            destination.delete()
            if (!temporary.renameTo(destination)) {
                throw IOException("Could not install bundled TeX packages")
            }
            checksum.writeText(expectedHash)
        } finally {
            temporary.delete()
        }

        return destination
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().buffered().use { input ->
            val buffer = ByteArray(DEFAULT_BUFFER_SIZE)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") {
            (it.toInt() and 0xff).toString(16).padStart(2, '0')
        }
    }
}

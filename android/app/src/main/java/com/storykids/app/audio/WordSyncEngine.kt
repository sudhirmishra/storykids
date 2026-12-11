package com.storykids.app.audio

import com.storykids.app.data.WordTiming
import kotlin.math.max
import kotlin.math.min

data class WordClipRange(
    val startMs: Long,
    val endMs: Long,
) {
    val durationMs: Long get() = (endMs - startMs).coerceAtLeast(0L)
}

/**
 * Pure word-sync and sub-clip math matching StoryKids web `player.js` tolerances.
 */
object WordSyncEngine {
    const val LEAD_TOLERANCE_MS: Long = 35L
    const val TRAIL_TOLERANCE_MS: Long = 60L
    const val CLIP_PAD_BEFORE_MS: Long = 28L
    const val CLIP_PAD_AFTER_MS: Long = 65L
    const val CLIP_MIN_DURATION_MS: Long = 140L

    /**
     * Find the active word index for a playback position in milliseconds, or -1 if none matches.
     */
    fun findActiveWordIndex(positionMs: Long, words: List<WordTiming>): Int {
        if (words.isEmpty() || positionMs < 0L) return -1
        for (i in words.indices) {
            val w = words[i]
            if (positionMs >= w.startMs - LEAD_TOLERANCE_MS &&
                positionMs <= w.endMs + TRAIL_TOLERANCE_MS
            ) {
                return i
            }
        }
        return -1
    }

    /**
     * Compute a padded, clamped [startMs, endMs] range for playing a single tapped word cleanly.
     */
    fun computeWordClipRange(
        wordStartMs: Long,
        wordEndMs: Long,
        trackDurationMs: Long? = null,
    ): WordClipRange {
        val safeWordStart = max(0L, wordStartMs)
        val safeWordEnd = max(safeWordStart, wordEndMs)

        val paddedStart = max(0L, safeWordStart - CLIP_PAD_BEFORE_MS)
        val rawEnd = max(
            paddedStart + CLIP_MIN_DURATION_MS,
            safeWordEnd + CLIP_PAD_AFTER_MS,
        )

        val clampedEnd = if (trackDurationMs != null && trackDurationMs > 0L) {
            min(rawEnd, trackDurationMs)
        } else {
            rawEnd
        }

        val finalEnd = max(paddedStart + 50L, clampedEnd)
        return WordClipRange(startMs = paddedStart, endMs = finalEnd)
    }
}

package com.storykids.app

import com.storykids.app.audio.WordSyncEngine
import com.storykids.app.data.WordTiming
import org.junit.Assert.assertEquals
import org.junit.Test

class WordSyncEngineTest {

    private val sampleWords = listOf(
        WordTiming(index = 0, display = "Deep", spoken = "Deep", startMs = 100L, endMs = 400L),
        WordTiming(index = 1, display = "in", spoken = "in", startMs = 500L, endMs = 620L),
        WordTiming(index = 2, display = "forest.", spoken = "forest", startMs = 1000L, endMs = 1450L),
    )

    @Test
    fun findActiveWordIndexRespectsTolerancesAndGaps() {
        assertEquals(-1, WordSyncEngine.findActiveWordIndex(0L, emptyList()))
        assertEquals(-1, WordSyncEngine.findActiveWordIndex(-10L, sampleWords))
        assertEquals(-1, WordSyncEngine.findActiveWordIndex(60L, sampleWords))
        // Within 35ms lead tolerance of 100ms
        assertEquals(0, WordSyncEngine.findActiveWordIndex(65L, sampleWords))
        // Inside word 0
        assertEquals(0, WordSyncEngine.findActiveWordIndex(250L, sampleWords))
        // Within 60ms trail tolerance of 400ms
        assertEquals(0, WordSyncEngine.findActiveWordIndex(460L, sampleWords))
        // Gap between word 1 (620+60=680) and word 2 (1000-35=965)
        assertEquals(-1, WordSyncEngine.findActiveWordIndex(800L, sampleWords))
        assertEquals(2, WordSyncEngine.findActiveWordIndex(1200L, sampleWords))
    }

    @Test
    fun computeWordClipRangePadsAndClampsCleanly() {
        // Normal word
        val normal = WordSyncEngine.computeWordClipRange(1000L, 1450L, trackDurationMs = 5000L)
        assertEquals(972L, normal.startMs)
        assertEquals(1515L, normal.endMs)

        // Very short word near 0ms enforces floor=0 and minDuration=140ms
        val shortStart = WordSyncEngine.computeWordClipRange(10L, 40L, trackDurationMs = 2000L)
        assertEquals(0L, shortStart.startMs)
        assertEquals(140L, shortStart.endMs)

        // Word at end of track clamps to track duration
        val nearEnd = WordSyncEngine.computeWordClipRange(1800L, 1980L, trackDurationMs = 2000L)
        assertEquals(1772L, nearEnd.startMs)
        assertEquals(2000L, nearEnd.endMs)
    }
}

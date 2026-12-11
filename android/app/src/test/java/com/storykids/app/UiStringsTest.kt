package com.storykids.app

import com.storykids.app.data.UiStringCatalog
import org.junit.Assert.assertEquals
import org.junit.Test

class UiStringsTest {

    @Test
    fun resolvesKnownLanguagesAndFallsBackToEnglish() {
        val en = UiStringCatalog.forLang("en")
        assertEquals("1 Story", en.storiesCount(1))
        assertEquals("2 Stories", en.storiesCount(2))
        assertEquals("Scene 3 of 8", en.sceneOf(3, 8))

        val hi = UiStringCatalog.forLang("hi")
        assertEquals("चित्र कहानियाँ", hi.shelfTitle)
        assertEquals("दृश्य 2 / 8", hi.sceneOf(2, 8))

        val es = UiStringCatalog.forLang("es")
        assertEquals("1 Cuento", es.storiesCount(1))
        assertEquals("3 Cuentos", es.storiesCount(3))

        val fallback = UiStringCatalog.forLang("zz")
        assertEquals(en.shelfTitle, fallback.shelfTitle)
    }
}

package com.storykids.app.data

data class UiStrings(
    val tagline: String,
    val shelfTitle: String,
    val storiesCount: (Int) -> String,
    val scenesCount: (Int) -> String,
    val ages: (String) -> String,
    val readListen: String,
    val sceneOf: (Int, Int) -> String,
    val tapHint: String,
    val greatJob: String,
    val storyMoral: String,
    val wordExplorer: String,
    val tryAnotherLang: String,
    val readAgain: String,
    val moreStories: String,
    val autoLabel: String,
    val illustrationPromptBadge: String,
    val storyboardPromptsBadge: String,
)

object UiStringCatalog {
    private val EN = UiStrings(
        tagline = "Tap, listen & read together",
        shelfTitle = "Picture Books",
        storiesCount = { n -> "$n ${if (n == 1) "Story" else "Stories"}" },
        scenesCount = { n -> "$n scenes" },
        ages = { a -> "Ages $a" },
        readListen = "Read & Listen",
        sceneOf = { i, n -> "Scene $i of $n" },
        tapHint = "Tap any word to hear it again",
        greatJob = "Great Job Reading!",
        storyMoral = "Story Moral",
        wordExplorer = "Tap a Word to Practice!",
        tryAnotherLang = "Try reading in another language:",
        readAgain = "Read Again",
        moreStories = "More Stories",
        autoLabel = "Auto",
        illustrationPromptBadge = "Illustration Prompt",
        storyboardPromptsBadge = "Storyboard Prompts",
    )

    private val HI = UiStrings(
        tagline = "सुनें, पढ़ें और शब्दों पर टैप करें",
        shelfTitle = "चित्र कहानियाँ",
        storiesCount = { n -> "$n कहानी" },
        scenesCount = { n -> "$n दृश्य" },
        ages = { a -> "उम्र $a" },
        readListen = "पढ़ें और सुनें",
        sceneOf = { i, n -> "दृश्य $i / $n" },
        tapHint = "दोबारा सुनने के लिए किसी भी शब्द पर टैप करें",
        greatJob = "शाबाश! कहानी पूरी हुई!",
        storyMoral = "कहानी की सीख",
        wordExplorer = "अभ्यास के लिए किसी शब्द पर टैप करें!",
        tryAnotherLang = "दूसरी भाषा में भी पढ़ें:",
        readAgain = "फिर से पढ़ें",
        moreStories = "और कहानियाँ",
        autoLabel = "ऑटो",
        illustrationPromptBadge = "चित्र विवरण",
        storyboardPromptsBadge = "स्टोरीबोर्ड प्रॉम्प्ट",
    )

    private val ES = UiStrings(
        tagline = "Toca, escucha y lee juntos",
        shelfTitle = "Cuentos Ilustrados",
        storiesCount = { n -> "$n ${if (n == 1) "Cuento" else "Cuentos"}" },
        scenesCount = { n -> "$n escenas" },
        ages = { a -> "Edades $a" },
        readListen = "Leer y Escuchar",
        sceneOf = { i, n -> "Escena $i de $n" },
        tapHint = "Toca cualquier palabra para escucharla de nuevo",
        greatJob = "¡Excelente Lectura!",
        storyMoral = "Moraleja",
        wordExplorer = "¡Toca una palabra para practicar!",
        tryAnotherLang = "Prueba leer en otro idioma:",
        readAgain = "Leer Otra Vez",
        moreStories = "Más Cuentos",
        autoLabel = "Auto",
        illustrationPromptBadge = "Guía de Ilustración",
        storyboardPromptsBadge = "Guiones Visuales",
    )

    private val map = mapOf(
        "en" to EN,
        "hi" to HI,
        "es" to ES,
    )

    fun forLang(langCode: String): UiStrings = map[langCode.lowercase()] ?: EN
}

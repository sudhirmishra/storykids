package com.storykids.app.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Catalog(
    @SerialName("app_name") val appName: String = "StoryKids",
    val tagline: String = "",
    val stories: List<CatalogStory> = emptyList(),
)

@Serializable
data class CatalogStory(
    val slug: String,
    @SerialName("default_lang") val defaultLang: String = "en",
    @SerialName("age_group") val ageGroup: String = "",
    val status: String = "published",
    val languages: List<LanguageInfo> = emptyList(),
    val translations: Map<String, StoryTranslation> = emptyMap(),
    @SerialName("cover_image") val coverImage: String? = null,
    @SerialName("cover_prompt") val coverPrompt: String? = null,
    @SerialName("scene_count") val sceneCount: Int = 0,
    @SerialName("data_url") val dataUrl: String = "",
) {
    fun translationFor(lang: String): StoryTranslation? =
        translations[lang] ?: translations[defaultLang] ?: translations.values.firstOrNull()
}

@Serializable
data class LanguageInfo(
    val code: String,
    val label: String,
    val native: String,
    val short: String,
) {
    val pillLabel: String
        get() = if (short == native) short else native
}

@Serializable
data class StoryTranslation(
    val title: String = "",
    val subtitle: String = "",
    val summary: String = "",
    val moral: String = "",
)

@Serializable
data class StoryDetail(
    val slug: String,
    @SerialName("default_lang") val defaultLang: String = "en",
    @SerialName("age_group") val ageGroup: String = "",
    val status: String = "published",
    val languages: List<LanguageInfo> = emptyList(),
    val translations: Map<String, StoryTranslation> = emptyMap(),
    @SerialName("cover_image") val coverImage: String? = null,
    @SerialName("cover_prompt") val coverPrompt: String? = null,
    @SerialName("scene_count") val sceneCount: Int = 0,
    val scenes: List<Scene> = emptyList(),
    @SerialName("featured_words") val featuredWords: Map<String, List<FeaturedWord>> = emptyMap(),
) {
    fun translationFor(lang: String): StoryTranslation? =
        translations[lang] ?: translations[defaultLang] ?: translations.values.firstOrNull()
}

@Serializable
data class Scene(
    @SerialName("scene_number") val sceneNumber: Int,
    val title: String = "",
    val mood: String = "",
    val setting: String = "",
    val image: SceneImage? = null,
    @SerialName("image_prompt") val imagePrompt: SceneImagePrompt? = null,
    val content: Map<String, SceneContent> = emptyMap(),
) {
    fun contentFor(lang: String, defaultLang: String): SceneContent? =
        content[lang] ?: content[defaultLang] ?: content.values.firstOrNull()
}

@Serializable
data class SceneImage(
    val url: String,
    val width: Int = 0,
    val height: Int = 0,
    val version: Int = 1,
    val alt: String = "",
)

@Serializable
data class SceneImagePrompt(
    @SerialName("prompt_text") val promptText: String,
    @SerialName("aspect_ratio") val aspectRatio: String = "4:3",
    @SerialName("style_tags") val styleTags: String = "",
    val version: Int = 1,
)

@Serializable
data class SceneContent(
    @SerialName("narration_text") val narrationText: String = "",
    @SerialName("script_type") val scriptType: String = "voiceover",
    @SerialName("script_version") val scriptVersion: Int = 0,
    @SerialName("audio_url") val audioUrl: String? = null,
    @SerialName("duration_ms") val durationMs: Long = 0L,
    val voice: String = "",
    val words: List<WordTiming> = emptyList(),
)

@Serializable
data class WordTiming(
    val index: Int = 0,
    val display: String,
    val spoken: String = "",
    @SerialName("start_ms") val startMs: Long = 0L,
    @SerialName("end_ms") val endMs: Long = 0L,
) {
    val effectiveSpoken: String
        get() = spoken.ifBlank { display }
}

@Serializable
data class FeaturedWord(
    val word: String,
    @SerialName("scene_number") val sceneNumber: Int = 1,
    @SerialName("audio_url") val audioUrl: String? = null,
    @SerialName("start_ms") val startMs: Long = 0L,
    @SerialName("end_ms") val endMs: Long = 0L,
)

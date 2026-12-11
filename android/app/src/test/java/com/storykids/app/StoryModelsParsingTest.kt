package com.storykids.app

import com.storykids.app.data.AssetTextReader
import com.storykids.app.data.StoryRepository
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test

class StoryModelsParsingTest {

    private val sampleCatalogJson = """
        {
          "app_name": "StoryKids",
          "tagline": "Tap, listen, and read magical stories in every language",
          "stories": [
            {
              "slug": "the-lion-and-the-mouse",
              "default_lang": "en",
              "age_group": "4-7",
              "status": "published",
              "languages": [
                {"code": "en", "label": "English", "native": "English", "short": "EN"},
                {"code": "hi", "label": "Hindi", "native": "हिन्दी", "short": "हिं"},
                {"code": "es", "label": "Spanish", "native": "Español", "short": "ES"}
              ],
              "translations": {
                "en": {
                  "title": "The Lion and the Mouse",
                  "subtitle": "A tiny friend with a giant heart",
                  "summary": "A mighty lion spares a little mouse.",
                  "moral": "No act of kindness is ever wasted."
                },
                "hi": {
                  "title": "शेर और चूहा",
                  "subtitle": "छोटा दोस्त, बड़ा दिल",
                  "summary": "एक शक्तिशाली शेर नन्हे चूहे को छोड़ देता है।",
                  "moral": "दया का कोई भी काम छोटा नहीं होता।"
                }
              },
              "cover_image": "assets/the-lion-and-the-mouse/images/scene_01_v1.webp",
              "cover_prompt": "Warm sunlit forest scene.",
              "scene_count": 2,
              "data_url": "data/stories/the-lion-and-the-mouse.json"
            }
          ]
        }
    """.trimIndent()

    private val sampleStoryJson = """
        {
          "slug": "the-lion-and-the-mouse",
          "default_lang": "en",
          "age_group": "4-7",
          "status": "published",
          "languages": [
            {"code": "en", "label": "English", "native": "English", "short": "EN"},
            {"code": "hi", "label": "Hindi", "native": "हिन्दी", "short": "हिं"}
          ],
          "translations": {
            "en": {
              "title": "The Lion and the Mouse",
              "subtitle": "A tiny friend",
              "summary": "Summary",
              "moral": "Kindness wins."
            },
            "hi": {
              "title": "शेर और चूहा",
              "subtitle": "छोटा दोस्त",
              "summary": "सारांश",
              "moral": "दया जीतती है।"
            }
          },
          "cover_image": null,
          "cover_prompt": "Fallback prompt",
          "scene_count": 2,
          "scenes": [
            {
              "scene_number": 1,
              "title": "The Sleepy King",
              "mood": "peaceful",
              "setting": "Sunlit clearing",
              "image": {
                "url": "assets/the-lion-and-the-mouse/images/scene_01_v1.webp",
                "width": 1152,
                "height": 864,
                "version": 1,
                "alt": "The Sleepy King"
              },
              "image_prompt": {
                "prompt_text": "Wide comic-art forest scene",
                "aspect_ratio": "4:3",
                "style_tags": "peaceful",
                "version": 1
              },
              "content": {
                "en": {
                  "narration_text": "Deep in a forest.",
                  "script_type": "voiceover",
                  "script_version": 1,
                  "audio_url": "assets/the-lion-and-the-mouse/audio/scene_01_en_v1.mp3",
                  "duration_ms": 2100,
                  "voice": "en-US-AnaNeural",
                  "words": [
                    {"index": 0, "display": "Deep", "spoken": "Deep", "start_ms": 100, "end_ms": 400},
                    {"index": 1, "display": "forest.", "spoken": "forest", "start_ms": 900, "end_ms": 1450}
                  ]
                }
              }
            },
            {
              "scene_number": 2,
              "title": "Prompt Only Scene",
              "mood": "playful",
              "setting": "Meadow",
              "image": null,
              "image_prompt": {
                "prompt_text": "Playful meadow scene without generated artwork yet",
                "aspect_ratio": "4:3",
                "style_tags": "playful",
                "version": 1
              },
              "content": {
                "hi": {
                  "narration_text": "नमस्ते नन्हे चूहे!",
                  "audio_url": null,
                  "duration_ms": 0,
                  "words": [
                    {"index": 0, "display": "नमस्ते", "spoken": "नमस्ते", "start_ms": 0, "end_ms": 370}
                  ]
                }
              }
            }
          ],
          "featured_words": {
            "en": [
              {
                "word": "forest",
                "scene_number": 1,
                "audio_url": "assets/the-lion-and-the-mouse/audio/scene_01_en_v1.mp3",
                "start_ms": 900,
                "end_ms": 1450
              }
            ]
          }
        }
    """.trimIndent()

    @Test
    fun parsesCatalogAndStoryWithMultilingualAndOptionalFields() = runTest {
        var storyReadCount = 0
        val reader = AssetTextReader { path ->
            when (path) {
                "data/catalog.json" -> sampleCatalogJson
                "data/stories/the-lion-and-the-mouse.json" -> {
                    storyReadCount++
                    sampleStoryJson
                }
                else -> error("Unexpected asset path: $path")
            }
        }

        val repo = StoryRepository(reader)
        val catalog = repo.loadCatalog()
        assertEquals("StoryKids", catalog.appName)
        assertEquals(1, catalog.stories.size)
        assertEquals("शेर और चूहा", catalog.stories.first().translationFor("hi")?.title)
        assertEquals("The Lion and the Mouse", catalog.stories.first().translationFor("fr")?.title)

        val story = repo.loadStory("the-lion-and-the-mouse")
        assertEquals(2, story.scenes.size)
        assertNotNull(story.scenes[0].image)
        assertNull(story.scenes[1].image)
        assertEquals("Playful meadow scene without generated artwork yet", story.scenes[1].imagePrompt?.promptText)
        assertEquals("forest", story.scenes[0].contentFor("en", "en")?.words?.get(1)?.effectiveSpoken)
        assertNull(story.scenes[1].contentFor("hi", "en")?.audioUrl)
        assertEquals(1, story.featuredWords["en"]?.size)

        // Second load hits in-memory cache
        repo.loadStory("the-lion-and-the-mouse")
        assertEquals(1, storyReadCount)
    }
}

package com.storykids.app.data

import android.content.res.AssetManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import java.util.concurrent.ConcurrentHashMap

fun interface AssetTextReader {
    fun readText(assetPath: String): String
}

class AndroidAssetTextReader(private val assets: AssetManager) : AssetTextReader {
    override fun readText(assetPath: String): String =
        assets.open(assetPath).bufferedReader(Charsets.UTF_8).use { it.readText() }
}

class StoryRepository(
    private val reader: AssetTextReader,
    private val json: Json = DefaultJson,
) {
    private val storyCache = ConcurrentHashMap<String, StoryDetail>()

    suspend fun loadCatalog(): Catalog = withContext(Dispatchers.IO) {
        val raw = reader.readText("data/catalog.json")
        json.decodeFromString<Catalog>(raw)
    }

    suspend fun loadStory(slug: String): StoryDetail {
        storyCache[slug]?.let { return it }
        return withContext(Dispatchers.IO) {
            val raw = reader.readText("data/stories/$slug.json")
            val parsed = json.decodeFromString<StoryDetail>(raw)
            storyCache[slug] = parsed
            parsed
        }
    }

    companion object {
        val DefaultJson: Json = Json {
            ignoreUnknownKeys = true
            isLenient = true
            coerceInputValues = true
        }
    }
}

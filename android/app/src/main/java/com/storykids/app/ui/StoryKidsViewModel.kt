package com.storykids.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.storykids.app.audio.StoryAudioController
import com.storykids.app.data.AndroidAssetTextReader
import com.storykids.app.data.Catalog
import com.storykids.app.data.FeaturedWord
import com.storykids.app.data.LanguageInfo
import com.storykids.app.data.LanguagePreferences
import com.storykids.app.data.Scene
import com.storykids.app.data.SceneContent
import com.storykids.app.data.StoryDetail
import com.storykids.app.data.StoryRepository
import com.storykids.app.data.UiStringCatalog
import com.storykids.app.data.UiStrings
import com.storykids.app.data.WordTiming
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class AppScreen {
    Library,
    Reader,
    Finish,
}

data class StoryKidsUiState(
    val screen: AppScreen = AppScreen.Library,
    val isLoading: Boolean = true,
    val errorMessage: String? = null,
    val catalog: Catalog? = null,
    val lang: String = "en",
    val story: StoryDetail? = null,
    val sceneIndex: Int = 0,
    val isPlaying: Boolean = false,
    val activeWordIndex: Int = -1,
    val tappedWordIndex: Int = -1,
    val playingExplorerWord: String? = null,
    val slowMode: Boolean = false,
    val autoAdvance: Boolean = true,
) {
    val uiStrings: UiStrings
        get() = UiStringCatalog.forLang(lang)

    val availableLanguages: List<LanguageInfo>
        get() {
            story?.let { return it.languages }
            val seen = LinkedHashMap<String, LanguageInfo>()
            catalog?.stories?.forEach { st ->
                st.languages.forEach { l -> seen.putIfAbsent(l.code, l) }
            }
            return seen.values.toList()
        }

    val currentScene: Scene?
        get() = story?.scenes?.getOrNull(sceneIndex)

    val currentContent: SceneContent?
        get() {
            val st = story ?: return null
            val sc = currentScene ?: return null
            return sc.contentFor(lang, st.defaultLang)
        }
}

class StoryKidsViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = StoryRepository(AndroidAssetTextReader(application.assets))
    private val languagePrefs = LanguagePreferences(application)

    private val _uiState = MutableStateFlow(
        StoryKidsUiState(lang = languagePrefs.getPreferredLanguage("en"))
    )
    val uiState: StateFlow<StoryKidsUiState> = _uiState.asStateFlow()

    private var autoAdvanceJob: Job? = null
    private var tappedClearJob: Job? = null

    private val audioController = StoryAudioController(
        context = application,
        scope = viewModelScope,
        onWordIndexChange = { idx ->
            _uiState.update { it.copy(activeWordIndex = idx) }
        },
        onPlayingChange = { playing ->
            _uiState.update { it.copy(isPlaying = playing) }
        },
        onNarrationEnded = {
            handleNarrationEnded()
        },
        onWordClipFinished = {
            tappedClearJob?.cancel()
            tappedClearJob = viewModelScope.launch {
                delay(160L)
                _uiState.update {
                    it.copy(tappedWordIndex = -1, playingExplorerWord = null)
                }
            }
        },
    )

    init {
        loadCatalog()
    }

    fun loadCatalog() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null) }
            runCatching { repository.loadCatalog() }
                .onSuccess { catalog ->
                    val availableCodes = catalog.stories
                        .flatMap { it.languages }
                        .map { it.code }
                        .distinct()
                    val currentLang = _uiState.value.lang
                    val resolvedLang = if (availableCodes.isNotEmpty() && currentLang !in availableCodes) {
                        availableCodes.first()
                    } else {
                        currentLang
                    }
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            catalog = catalog,
                            lang = resolvedLang,
                            screen = AppScreen.Library,
                        )
                    }
                }
                .onFailure { err ->
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            errorMessage = err.message ?: "Could not load stories",
                        )
                    }
                }
        }
    }

    fun selectLanguage(langCode: String, replayIfReading: Boolean = false) {
        cancelAutoAdvance()
        languagePrefs.setPreferredLanguage(langCode)
        val prev = _uiState.value
        _uiState.update {
            it.copy(
                lang = langCode,
                activeWordIndex = -1,
                tappedWordIndex = -1,
                playingExplorerWord = null,
            )
        }
        when (prev.screen) {
            AppScreen.Reader -> loadCurrentSceneAudio(autoPlay = replayIfReading)
            AppScreen.Finish -> {
                val slug = prev.story?.slug ?: return
                openStory(slug, startScene = 0)
            }
            AppScreen.Library -> Unit
        }
    }

    fun openStory(slug: String, startScene: Int = 0) {
        cancelAutoAdvance()
        viewModelScope.launch {
            runCatching { repository.loadStory(slug) }
                .onSuccess { detail ->
                    val preferredLang = _uiState.value.lang
                    val storyLang = if (detail.translations.containsKey(preferredLang)) {
                        preferredLang
                    } else {
                        detail.defaultLang
                    }
                    val safeIndex = startScene.coerceIn(0, (detail.scenes.size - 1).coerceAtLeast(0))
                    _uiState.update {
                        it.copy(
                            story = detail,
                            lang = storyLang,
                            sceneIndex = safeIndex,
                            screen = AppScreen.Reader,
                            activeWordIndex = -1,
                            tappedWordIndex = -1,
                            playingExplorerWord = null,
                            errorMessage = null,
                        )
                    }
                    loadCurrentSceneAudio(autoPlay = true)
                }
                .onFailure { err ->
                    _uiState.update {
                        it.copy(errorMessage = err.message ?: "Could not open story")
                    }
                }
        }
    }

    fun goToScene(index: Int, autoPlay: Boolean = true) {
        cancelAutoAdvance()
        val story = _uiState.value.story ?: return
        if (index < 0) return
        if (index >= story.scenes.size) {
            showFinishScreen()
            return
        }
        _uiState.update {
            it.copy(
                sceneIndex = index,
                activeWordIndex = -1,
                tappedWordIndex = -1,
            )
        }
        loadCurrentSceneAudio(autoPlay = autoPlay)
    }

    fun nextScene() {
        goToScene(_uiState.value.sceneIndex + 1, autoPlay = true)
    }

    fun prevScene() {
        goToScene(_uiState.value.sceneIndex - 1, autoPlay = true)
    }

    fun togglePlay() {
        cancelAutoAdvance()
        audioController.togglePlay()
    }

    fun replayScene() {
        cancelAutoAdvance()
        audioController.replay()
    }

    fun toggleSlowMode() {
        val nextSlow = !_uiState.value.slowMode
        _uiState.update { it.copy(slowMode = nextSlow) }
        audioController.setPlaybackRate(if (nextSlow) 0.8f else 1.0f)
    }

    fun toggleAutoAdvance() {
        val nextAuto = !_uiState.value.autoAdvance
        if (!nextAuto) cancelAutoAdvance()
        _uiState.update { it.copy(autoAdvance = nextAuto) }
    }

    fun tapCaptionWord(index: Int, word: WordTiming) {
        cancelAutoAdvance()
        tappedClearJob?.cancel()
        val state = _uiState.value
        val content = state.currentContent ?: return
        _uiState.update {
            it.copy(
                activeWordIndex = -1,
                tappedWordIndex = index,
            )
        }
        audioController.playWordSegment(
            audioUrl = content.audioUrl,
            startMs = word.startMs,
            endMs = word.endMs,
            spokenText = word.effectiveSpoken,
            lang = state.lang,
            trackDurationMs = content.durationMs.takeIf { it > 0L },
        )
    }

    fun tapExplorerWord(item: FeaturedWord) {
        cancelAutoAdvance()
        tappedClearJob?.cancel()
        val state = _uiState.value
        _uiState.update { it.copy(playingExplorerWord = item.word) }
        audioController.playWordSegment(
            audioUrl = item.audioUrl,
            startMs = item.startMs,
            endMs = item.endMs,
            spokenText = item.word,
            lang = state.lang,
            trackDurationMs = null,
        )
    }

    fun readAgain() {
        val slug = _uiState.value.story?.slug ?: return
        openStory(slug, startScene = 0)
    }

    fun backToLibrary() {
        cancelAutoAdvance()
        tappedClearJob?.cancel()
        audioController.stop()
        _uiState.update {
            it.copy(
                screen = AppScreen.Library,
                story = null,
                sceneIndex = 0,
                activeWordIndex = -1,
                tappedWordIndex = -1,
                playingExplorerWord = null,
            )
        }
    }

    fun onAppPaused() {
        cancelAutoAdvance()
        audioController.pause()
        audioController.stopWordClip()
    }

    private fun showFinishScreen() {
        cancelAutoAdvance()
        audioController.stop()
        _uiState.update {
            it.copy(
                screen = AppScreen.Finish,
                activeWordIndex = -1,
                tappedWordIndex = -1,
                playingExplorerWord = null,
            )
        }
    }

    private fun handleNarrationEnded() {
        val state = _uiState.value
        val story = state.story ?: return
        if (!state.autoAdvance || state.screen != AppScreen.Reader) return

        cancelAutoAdvance()
        autoAdvanceJob = viewModelScope.launch {
            delay(950L)
            val latest = _uiState.value
            if (!latest.autoAdvance || latest.screen != AppScreen.Reader) return@launch
            if (latest.sceneIndex < story.scenes.size - 1) {
                goToScene(latest.sceneIndex + 1, autoPlay = true)
            } else {
                showFinishScreen()
            }
        }
    }

    private fun loadCurrentSceneAudio(autoPlay: Boolean) {
        val state = _uiState.value
        val content = state.currentContent
        audioController.loadSceneAudio(
            audioUrl = content?.audioUrl,
            durationMs = content?.durationMs ?: 0L,
            words = content?.words ?: emptyList(),
            lang = state.lang,
            autoPlay = autoPlay,
        )
    }

    private fun cancelAutoAdvance() {
        autoAdvanceJob?.cancel()
        autoAdvanceJob = null
    }

    override fun onCleared() {
        cancelAutoAdvance()
        tappedClearJob?.cancel()
        audioController.release()
        super.onCleared()
    }
}

package com.storykids.app.audio

import android.content.Context
import android.net.Uri
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackParameters
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import com.storykids.app.data.WordTiming
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.util.Locale

/**
 * Native StoryKids audio engine backed by Media3 ExoPlayer:
 * - Full-scene narration playback with ~60fps karaoke word highlighting
 * - Dedicated clipped word player for instant tap-a-word replay from bundled APK assets
 * - Graceful Android TextToSpeech fallback when scene audio is absent
 */
class StoryAudioController(
    context: Context,
    private val scope: CoroutineScope,
    private val onWordIndexChange: (Int) -> Unit,
    private val onPlayingChange: (Boolean) -> Unit,
    private val onNarrationEnded: () -> Unit,
    private val onWordClipFinished: () -> Unit,
) {
    private val appContext = context.applicationContext

    private val speechAudioAttributes = AudioAttributes.Builder()
        .setUsage(C.USAGE_MEDIA)
        .setContentType(C.AUDIO_CONTENT_TYPE_SPEECH)
        .build()

    private val narrationPlayer: ExoPlayer = ExoPlayer.Builder(appContext)
        .setAudioAttributes(speechAudioAttributes, true)
        .setHandleAudioBecomingNoisy(true)
        .build()

    private val wordPlayer: ExoPlayer = ExoPlayer.Builder(appContext)
        .setAudioAttributes(speechAudioAttributes, false)
        .build()

    private var tts: TextToSpeech? = null
    private var ttsReady: Boolean = false

    private var currentAudioUrl: String? = null
    private var currentDurationMs: Long = 0L
    private var currentWords: List<WordTiming> = emptyList()
    private var currentLang: String = "en"
    private var playbackRate: Float = 1.0f

    private var syncJob: Job? = null
    private var lastHighlightedIndex: Int = -1

    private val narrationListener = object : Player.Listener {
        override fun onIsPlayingChanged(isPlaying: Boolean) {
            onPlayingChange(isPlaying)
            if (isPlaying) {
                startSyncLoop()
            } else {
                stopSyncLoop()
            }
        }

        override fun onPlaybackStateChanged(playbackState: Int) {
            if (playbackState == Player.STATE_ENDED) {
                stopSyncLoop()
                lastHighlightedIndex = -1
                onWordIndexChange(-1)
                onPlayingChange(false)
                onNarrationEnded()
            }
        }
    }

    private val wordListener = object : Player.Listener {
        override fun onPlaybackStateChanged(playbackState: Int) {
            if (playbackState == Player.STATE_ENDED) {
                onWordClipFinished()
            }
        }
    }

    init {
        narrationPlayer.addListener(narrationListener)
        wordPlayer.addListener(wordListener)
        tts = TextToSpeech(appContext) { status ->
            ttsReady = (status == TextToSpeech.SUCCESS)
            if (ttsReady) {
                tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) = Unit

                    override fun onDone(utteranceId: String?) {
                        scope.launch(Dispatchers.Main) { onWordClipFinished() }
                    }

                    @Deprecated("Deprecated in Java")
                    override fun onError(utteranceId: String?) {
                        scope.launch(Dispatchers.Main) { onWordClipFinished() }
                    }

                    override fun onError(utteranceId: String?, errorCode: Int) {
                        scope.launch(Dispatchers.Main) { onWordClipFinished() }
                    }
                })
            }
        }
    }

    fun loadSceneAudio(
        audioUrl: String?,
        durationMs: Long,
        words: List<WordTiming>,
        lang: String,
        autoPlay: Boolean,
    ) {
        stop()
        currentAudioUrl = audioUrl
        currentDurationMs = durationMs
        currentWords = words
        currentLang = lang
        lastHighlightedIndex = -1

        if (!audioUrl.isNullOrBlank()) {
            val mediaItem = MediaItem.fromUri(assetUri(audioUrl))
            narrationPlayer.setMediaItem(mediaItem)
            narrationPlayer.playbackParameters = PlaybackParameters(playbackRate)
            narrationPlayer.prepare()
            narrationPlayer.playWhenReady = autoPlay
        } else {
            narrationPlayer.clearMediaItems()
            narrationPlayer.playWhenReady = false
        }
    }

    fun setPlaybackRate(rate: Float) {
        playbackRate = rate
        narrationPlayer.playbackParameters = PlaybackParameters(rate)
    }

    fun play() {
        stopWordClip()
        if (currentAudioUrl.isNullOrBlank()) return
        if (narrationPlayer.playbackState == Player.STATE_ENDED) {
            narrationPlayer.seekTo(0L)
        }
        narrationPlayer.playbackParameters = PlaybackParameters(playbackRate)
        narrationPlayer.playWhenReady = true
        narrationPlayer.play()
    }

    fun pause() {
        narrationPlayer.pause()
    }

    fun togglePlay() {
        if (narrationPlayer.isPlaying) {
            pause()
        } else {
            play()
        }
    }

    fun replay() {
        stopWordClip()
        if (currentAudioUrl.isNullOrBlank()) return
        lastHighlightedIndex = -1
        onWordIndexChange(-1)
        narrationPlayer.seekTo(0L)
        narrationPlayer.playbackParameters = PlaybackParameters(playbackRate)
        narrationPlayer.playWhenReady = true
        narrationPlayer.play()
    }

    fun stop() {
        stopWordClip()
        stopSyncLoop()
        narrationPlayer.playWhenReady = false
        narrationPlayer.pause()
        if (narrationPlayer.mediaItemCount > 0) {
            narrationPlayer.seekTo(0L)
        }
        lastHighlightedIndex = -1
        onWordIndexChange(-1)
        onPlayingChange(false)
    }

    fun stopWordClip() {
        wordPlayer.stop()
        wordPlayer.clearMediaItems()
        tts?.stop()
    }

    fun playWordSegment(
        audioUrl: String?,
        startMs: Long,
        endMs: Long,
        spokenText: String,
        lang: String,
        trackDurationMs: Long? = null,
    ) {
        if (narrationPlayer.isPlaying) {
            narrationPlayer.pause()
        }
        stopWordClip()

        val targetUrl = audioUrl?.takeIf { it.isNotBlank() } ?: currentAudioUrl
        if (!targetUrl.isNullOrBlank() && endMs > startMs) {
            val effectiveTrackDur = trackDurationMs ?: currentDurationMs.takeIf { it > 0L }
            val clip = WordSyncEngine.computeWordClipRange(
                wordStartMs = startMs,
                wordEndMs = endMs,
                trackDurationMs = effectiveTrackDur,
            )
            val clippedItem = MediaItem.Builder()
                .setUri(assetUri(targetUrl))
                .setClippingConfiguration(
                    MediaItem.ClippingConfiguration.Builder()
                        .setStartPositionMs(clip.startMs)
                        .setEndPositionMs(clip.endMs)
                        .build()
                )
                .build()
            wordPlayer.setMediaItem(clippedItem)
            wordPlayer.playbackParameters = PlaybackParameters(minOf(1.0f, playbackRate))
            wordPlayer.prepare()
            wordPlayer.playWhenReady = true
            return
        }

        // Fallback to Android TextToSpeech when bundled audio is unavailable
        val engine = tts
        if (ttsReady && engine != null && spokenText.isNotBlank()) {
            engine.language = localeForLang(lang.ifBlank { currentLang })
            engine.setSpeechRate(0.9f)
            engine.speak(spokenText, TextToSpeech.QUEUE_FLUSH, null, "word_${System.nanoTime()}")
        } else {
            onWordClipFinished()
        }
    }

    fun release() {
        stopSyncLoop()
        narrationPlayer.removeListener(narrationListener)
        wordPlayer.removeListener(wordListener)
        narrationPlayer.release()
        wordPlayer.release()
        tts?.stop()
        tts?.shutdown()
        tts = null
    }

    private fun startSyncLoop() {
        stopSyncLoop()
        syncJob = scope.launch {
            while (isActive && narrationPlayer.isPlaying) {
                val posMs = narrationPlayer.currentPosition
                val idx = WordSyncEngine.findActiveWordIndex(posMs, currentWords)
                if (idx != lastHighlightedIndex) {
                    lastHighlightedIndex = idx
                    onWordIndexChange(idx)
                }
                delay(16L)
            }
        }
    }

    private fun stopSyncLoop() {
        syncJob?.cancel()
        syncJob = null
    }

    private fun assetUri(relativePath: String): Uri {
        val clean = relativePath.trimStart('/')
        return Uri.parse("asset:///$clean")
    }

    private fun localeForLang(langCode: String): Locale = when (langCode.lowercase()) {
        "hi" -> Locale.forLanguageTag("hi-IN")
        "es" -> Locale.forLanguageTag("es-MX")
        "fr" -> Locale.FRANCE
        "de" -> Locale.GERMANY
        else -> Locale.US
    }
}

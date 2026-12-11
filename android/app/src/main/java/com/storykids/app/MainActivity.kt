package com.storykids.app

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.storykids.app.ui.AppScreen
import com.storykids.app.ui.StoryKidsViewModel
import com.storykids.app.ui.screens.FinishScreen
import com.storykids.app.ui.screens.LibraryScreen
import com.storykids.app.ui.screens.ReaderScreen
import com.storykids.app.ui.theme.StoryKidsTheme

class MainActivity : ComponentActivity() {
    private val viewModel: StoryKidsViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val warmBg = Color.parseColor("#FFF9F0")
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.light(warmBg, warmBg),
            navigationBarStyle = SystemBarStyle.light(warmBg, warmBg),
        )
        setContent {
            StoryKidsTheme {
                StoryKidsRoot(viewModel = viewModel)
            }
        }
    }

    override fun onPause() {
        super.onPause()
        viewModel.onAppPaused()
    }
}

@Composable
private fun StoryKidsRoot(viewModel: StoryKidsViewModel) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()

    BackHandler(enabled = uiState.screen != AppScreen.Library) {
        viewModel.backToLibrary()
    }

    when (uiState.screen) {
        AppScreen.Library -> LibraryScreen(
            uiState = uiState,
            onSelectLanguage = { viewModel.selectLanguage(it) },
            onOpenStory = { viewModel.openStory(it) },
            onRetry = { viewModel.loadCatalog() },
        )

        AppScreen.Reader -> ReaderScreen(
            uiState = uiState,
            onBack = { viewModel.backToLibrary() },
            onSelectLanguage = { viewModel.selectLanguage(it, replayIfReading = true) },
            onGoToScene = { viewModel.goToScene(it, autoPlay = true) },
            onPrevScene = { viewModel.prevScene() },
            onNextScene = { viewModel.nextScene() },
            onTogglePlay = { viewModel.togglePlay() },
            onReplay = { viewModel.replayScene() },
            onToggleSlowMode = { viewModel.toggleSlowMode() },
            onToggleAutoAdvance = { viewModel.toggleAutoAdvance() },
            onTapWord = { idx, word -> viewModel.tapCaptionWord(idx, word) },
        )

        AppScreen.Finish -> FinishScreen(
            uiState = uiState,
            onTapExplorerWord = { viewModel.tapExplorerWord(it) },
            onSelectLanguage = { viewModel.selectLanguage(it) },
            onReadAgain = { viewModel.readAgain() },
            onMoreStories = { viewModel.backToLibrary() },
        )
    }
}

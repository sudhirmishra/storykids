package com.storykids.app.ui.screens

import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.rounded.Pause
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Replay
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import com.storykids.app.data.Scene
import com.storykids.app.data.UiStrings
import com.storykids.app.data.WordTiming
import com.storykids.app.ui.StoryKidsUiState
import com.storykids.app.ui.components.LanguagePills
import com.storykids.app.ui.theme.StoryKidsColors
import kotlinx.coroutines.flow.distinctUntilChanged

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ReaderScreen(
    uiState: StoryKidsUiState,
    onBack: () -> Unit,
    onSelectLanguage: (String) -> Unit,
    onGoToScene: (Int) -> Unit,
    onPrevScene: () -> Unit,
    onNextScene: () -> Unit,
    onTogglePlay: () -> Unit,
    onReplay: () -> Unit,
    onToggleSlowMode: () -> Unit,
    onToggleAutoAdvance: () -> Unit,
    onTapWord: (Int, WordTiming) -> Unit,
) {
    val story = uiState.story ?: return
    val scenes = story.scenes
    if (scenes.isEmpty()) return

    val ui = uiState.uiStrings
    val trans = story.translationFor(uiState.lang)
    val title = trans?.title?.ifBlank { story.slug } ?: story.slug
    val currentContent = uiState.currentContent

    val pagerState = rememberPagerState(
        initialPage = uiState.sceneIndex.coerceIn(0, scenes.lastIndex),
        pageCount = { scenes.size },
    )

    val latestSceneIndex by rememberUpdatedState(uiState.sceneIndex)

    // Sync ViewModel sceneIndex -> Pager
    LaunchedEffect(uiState.sceneIndex) {
        val target = uiState.sceneIndex.coerceIn(0, scenes.lastIndex)
        if (pagerState.currentPage != target) {
            pagerState.animateScrollToPage(target)
        }
    }

    // Sync User Swipe -> ViewModel
    LaunchedEffect(pagerState) {
        snapshotFlow { pagerState.settledPage }
            .distinctUntilChanged()
            .collect { settled ->
                if (settled != latestSceneIndex) {
                    onGoToScene(settled)
                }
            }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(StoryKidsColors.BgApp)
            .statusBarsPadding()
            .navigationBarsPadding(),
    ) {
        // Top Header
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Surface(
                onClick = onBack,
                shape = CircleShape,
                color = StoryKidsColors.Surface,
                border = BorderStroke(1.dp, StoryKidsColors.Border),
                modifier = Modifier.size(40.dp),
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowLeft,
                        contentDescription = "Back to library",
                        tint = StoryKidsColors.Ink,
                    )
                }
            }

            Column(
                modifier = Modifier.weight(1f),
                horizontalAlignment = Alignment.Start,
            ) {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = ui.sceneOf(uiState.sceneIndex + 1, scenes.size),
                    style = MaterialTheme.typography.labelMedium,
                    color = StoryKidsColors.Muted,
                )
            }

            LanguagePills(
                languages = story.languages,
                selectedCode = uiState.lang,
                onSelect = onSelectLanguage,
                compact = true,
            )
        }

        // Progress Dots Bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            scenes.indices.forEach { idx ->
                val isDone = idx < uiState.sceneIndex
                val isActive = idx == uiState.sceneIndex
                val color = when {
                    isActive -> StoryKidsColors.Sun
                    isDone -> StoryKidsColors.HighlightRing.copy(alpha = 0.55f)
                    else -> StoryKidsColors.Border
                }
                Box(
                    modifier = Modifier
                        .weight(if (isActive) 1.8f else 1f)
                        .height(7.dp)
                        .clip(RoundedCornerShape(999.dp))
                        .background(color)
                        .clickable { onGoToScene(idx) },
                )
            }
        }

        // Swipeable Artwork Stage
        HorizontalPager(
            state = pagerState,
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 8.dp),
            pageSpacing = 12.dp,
        ) { pageIdx ->
            SceneArtCard(
                scene = scenes[pageIdx],
                scenePosition = pageIdx,
                totalScenes = scenes.size,
                isPlaying = uiState.isPlaying && pageIdx == uiState.sceneIndex,
                ui = ui,
                onPrev = onPrevScene,
                onNext = onNextScene,
            )
        }

        // Interactive Tappable Captions Card
        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f)
                .padding(horizontal = 14.dp, vertical = 4.dp),
            shape = RoundedCornerShape(20.dp),
            color = StoryKidsColors.Surface,
            border = BorderStroke(1.dp, StoryKidsColors.Border),
            shadowElevation = 2.dp,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(horizontal = 14.dp, vertical = 12.dp),
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    modifier = Modifier.padding(bottom = 8.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .clip(CircleShape)
                            .background(StoryKidsColors.Teal),
                    )
                    Text(
                        text = ui.tapHint,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold,
                        color = StoryKidsColors.Muted,
                    )
                }

                val words = currentContent?.words.orEmpty()
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .weight(1f)
                        .verticalScroll(rememberScrollState()),
                ) {
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        words.forEachIndexed { idx, word ->
                            val isActive = idx == uiState.activeWordIndex
                            val isTapped = idx == uiState.tappedWordIndex
                            val isSpoken = uiState.activeWordIndex >= 0 && idx < uiState.activeWordIndex
                            WordTokenChip(
                                text = word.display,
                                isActive = isActive,
                                isTapped = isTapped,
                                isSpoken = isSpoken,
                                onClick = { onTapWord(idx, word) },
                            )
                        }
                    }
                }
            }
        }

        // Kid-Friendly Controls Dock
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            NavCircleButton(
                enabled = uiState.sceneIndex > 0,
                primary = false,
                onClick = onPrevScene,
            ) {
                Icon(
                    imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowLeft,
                    contentDescription = "Previous scene",
                )
            }

            Surface(
                onClick = onReplay,
                shape = CircleShape,
                color = StoryKidsColors.Surface,
                border = BorderStroke(1.dp, StoryKidsColors.Border),
                modifier = Modifier.size(44.dp),
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        imageVector = Icons.Rounded.Replay,
                        contentDescription = "Replay scene",
                        tint = StoryKidsColors.Ink,
                        modifier = Modifier.size(20.dp),
                    )
                }
            }

            // Big Play/Pause Sun Button
            Surface(
                onClick = onTogglePlay,
                shape = CircleShape,
                color = StoryKidsColors.Sun,
                shadowElevation = 5.dp,
                modifier = Modifier.size(62.dp),
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        imageVector = if (uiState.isPlaying) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                        contentDescription = if (uiState.isPlaying) "Pause" else "Play",
                        tint = Color.White,
                        modifier = Modifier.size(34.dp),
                    )
                }
            }

            ControlTogglePill(
                label = if (uiState.slowMode) "0.8x" else "1.0x",
                active = uiState.slowMode,
                onClick = onToggleSlowMode,
            )

            ControlTogglePill(
                label = ui.autoLabel,
                active = uiState.autoAdvance,
                onClick = onToggleAutoAdvance,
            )

            NavCircleButton(
                enabled = true,
                primary = true,
                onClick = onNextScene,
            ) {
                Icon(
                    imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowRight,
                    contentDescription = "Next scene",
                )
            }
        }
    }
}

@Composable
private fun SceneArtCard(
    scene: Scene,
    scenePosition: Int,
    totalScenes: Int,
    isPlaying: Boolean,
    ui: UiStrings,
    onPrev: () -> Unit,
    onNext: () -> Unit,
) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .aspectRatio(4f / 3f),
        shape = RoundedCornerShape(22.dp),
        color = StoryKidsColors.SunSoft,
        border = BorderStroke(1.dp, StoryKidsColors.Border),
        shadowElevation = 4.dp,
    ) {
        Box(modifier = Modifier.fillMaxSize()) {
            val imageUrl = scene.image?.url
            if (!imageUrl.isNullOrBlank()) {
                AsyncImage(
                    model = "file:///android_asset/${imageUrl.trimStart('/')}",
                    contentDescription = scene.image.alt.ifBlank { scene.title },
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize(),
                )
            } else {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                listOf(StoryKidsColors.SunSoft, StoryKidsColors.BgOuter)
                            )
                        )
                        .verticalScroll(rememberScrollState())
                        .padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Surface(
                            color = StoryKidsColors.Surface,
                            shape = RoundedCornerShape(999.dp),
                        ) {
                            Text(
                                text = "🎨 ${ui.illustrationPromptBadge}",
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                color = StoryKidsColors.SunDeep,
                            )
                        }
                        if (scene.mood.isNotBlank()) {
                            Surface(
                                color = StoryKidsColors.TapBg,
                                shape = RoundedCornerShape(999.dp),
                            ) {
                                Text(
                                    text = scene.mood.replaceFirstChar { it.uppercase() },
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = StoryKidsColors.TapInk,
                                )
                            }
                        }
                    }

                    Text(
                        text = scene.title.ifBlank { "Scene ${scenePosition + 1}" },
                        style = MaterialTheme.typography.titleMedium,
                        color = StoryKidsColors.Ink,
                    )
                    Text(
                        text = scene.imagePrompt?.promptText ?: scene.setting,
                        style = MaterialTheme.typography.bodyMedium,
                        color = StoryKidsColors.Ink.copy(alpha = 0.85f),
                    )
                }
            }

            if (isPlaying) {
                Surface(
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(10.dp),
                    shape = RoundedCornerShape(999.dp),
                    color = StoryKidsColors.Ink.copy(alpha = 0.72f),
                ) {
                    Text(
                        text = "🔊",
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                        fontSize = 13.sp,
                    )
                }
            }

            // Subtle edge navigation overlays
            if (scenePosition > 0) {
                IconButton(
                    onClick = onPrev,
                    modifier = Modifier
                        .align(Alignment.CenterStart)
                        .padding(6.dp)
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(Color.Black.copy(alpha = 0.28f)),
                ) {
                    Icon(
                        imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowLeft,
                        contentDescription = "Previous",
                        tint = Color.White,
                    )
                }
            }

            if (scenePosition < totalScenes) {
                IconButton(
                    onClick = onNext,
                    modifier = Modifier
                        .align(Alignment.CenterEnd)
                        .padding(6.dp)
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(Color.Black.copy(alpha = 0.28f)),
                ) {
                    Icon(
                        imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowRight,
                        contentDescription = "Next",
                        tint = Color.White,
                    )
                }
            }
        }
    }
}

@Composable
private fun WordTokenChip(
    text: String,
    isActive: Boolean,
    isTapped: Boolean,
    isSpoken: Boolean,
    onClick: () -> Unit,
) {
    val bgColor by animateColorAsState(
        targetValue = when {
            isTapped -> StoryKidsColors.TapBg
            isActive -> StoryKidsColors.HighlightBg
            else -> Color.Transparent
        },
        label = "wordBg",
    )
    val borderColor = when {
        isTapped -> StoryKidsColors.Teal
        isActive -> StoryKidsColors.HighlightRing
        else -> Color.Transparent
    }
    val textColor = when {
        isTapped -> StoryKidsColors.TapInk
        isActive -> StoryKidsColors.Ink
        isSpoken -> StoryKidsColors.SpokenInk
        else -> StoryKidsColors.Ink
    }

    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(10.dp))
            .background(bgColor)
            .border(width = 1.5.dp, color = borderColor, shape = RoundedCornerShape(10.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 6.dp, vertical = 4.dp),
    ) {
        Text(
            text = text,
            fontSize = 20.sp,
            lineHeight = 26.sp,
            fontWeight = if (isActive || isTapped) FontWeight.ExtraBold else FontWeight.Bold,
            color = textColor,
        )
    }
}

@Composable
private fun NavCircleButton(
    enabled: Boolean,
    primary: Boolean,
    onClick: () -> Unit,
    content: @Composable () -> Unit,
) {
    val bg = when {
        !enabled -> StoryKidsColors.PillTrack.copy(alpha = 0.6f)
        primary -> StoryKidsColors.SunSoft
        else -> StoryKidsColors.Surface
    }
    val fg = when {
        !enabled -> StoryKidsColors.Muted.copy(alpha = 0.45f)
        primary -> StoryKidsColors.SunDeep
        else -> StoryKidsColors.Ink
    }
    Surface(
        onClick = onClick,
        enabled = enabled,
        shape = CircleShape,
        color = bg,
        contentColor = fg,
        border = BorderStroke(1.dp, if (primary) StoryKidsColors.Sun else StoryKidsColors.Border),
        modifier = Modifier.size(44.dp),
    ) {
        Box(contentAlignment = Alignment.Center) {
            content()
        }
    }
}

@Composable
private fun ControlTogglePill(
    label: String,
    active: Boolean,
    onClick: () -> Unit,
) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(999.dp),
        color = if (active) StoryKidsColors.TapBg else StoryKidsColors.Surface,
        border = BorderStroke(
            1.dp,
            if (active) StoryKidsColors.Teal else StoryKidsColors.Border,
        ),
    ) {
        Text(
            text = label,
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 9.dp),
            color = if (active) StoryKidsColors.TapInk else StoryKidsColors.PillInk,
            fontWeight = FontWeight.ExtraBold,
            fontSize = 12.sp,
        )
    }
}

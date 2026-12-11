package com.storykids.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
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
import com.storykids.app.data.CatalogStory
import com.storykids.app.data.UiStrings
import com.storykids.app.ui.StoryKidsUiState
import com.storykids.app.ui.components.LanguagePills
import com.storykids.app.ui.theme.StoryKidsColors

@Composable
fun LibraryScreen(
    uiState: StoryKidsUiState,
    onSelectLanguage: (String) -> Unit,
    onOpenStory: (String) -> Unit,
    onRetry: () -> Unit,
) {
    val ui = uiState.uiStrings
    val stories = uiState.catalog?.stories.orEmpty()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(StoryKidsColors.BgApp)
            .statusBarsPadding(),
    ) {
        // Brand Header
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 18.dp, vertical = 14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Text(text = "☀️", fontSize = 30.sp)
                    Column {
                        Text(
                            text = uiState.catalog?.appName ?: "StoryKids",
                            style = MaterialTheme.typography.headlineMedium,
                            color = StoryKidsColors.Ink,
                        )
                        Text(
                            text = ui.tagline,
                            style = MaterialTheme.typography.bodyMedium,
                            color = StoryKidsColors.Muted,
                        )
                    }
                }
            }

            if (uiState.availableLanguages.isNotEmpty()) {
                LanguagePills(
                    languages = uiState.availableLanguages,
                    selectedCode = uiState.lang,
                    onSelect = onSelectLanguage,
                )
            }
        }

        when {
            uiState.isLoading -> {
                Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator(color = StoryKidsColors.Sun)
                }
            }
            uiState.errorMessage != null && stories.isEmpty() -> {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(24.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Text(
                            text = uiState.errorMessage,
                            color = Color(0xFFB91C1C),
                            style = MaterialTheme.typography.bodyLarge,
                        )
                        Button(onClick = onRetry) {
                            Text("Retry")
                        }
                    }
                }
            }
            else -> {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(start = 18.dp, end = 18.dp, bottom = 28.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp),
                ) {
                    item {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(top = 4.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text(
                                text = ui.shelfTitle,
                                style = MaterialTheme.typography.titleLarge,
                            )
                            Surface(
                                color = StoryKidsColors.SunSoft,
                                shape = RoundedCornerShape(999.dp),
                            ) {
                                Text(
                                    text = ui.storiesCount(stories.size),
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 5.dp),
                                    color = StoryKidsColors.SunDeep,
                                    fontWeight = FontWeight.ExtraBold,
                                    fontSize = 12.sp,
                                )
                            }
                        }
                    }

                    items(stories, key = { it.slug }) { story ->
                        StoryCard(
                            story = story,
                            lang = uiState.lang,
                            ui = ui,
                            onClick = { onOpenStory(story.slug) },
                        )
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun StoryCard(
    story: CatalogStory,
    lang: String,
    ui: UiStrings,
    onClick: () -> Unit,
) {
    val trans = story.translationFor(lang)
    val title = trans?.title?.ifBlank { story.slug } ?: story.slug
    val subtitle = trans?.summary?.ifBlank { trans.subtitle }.orEmpty()

    Card(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = StoryKidsColors.Surface),
        border = BorderStroke(1.dp, StoryKidsColors.Border),
        elevation = CardDefaults.cardElevation(defaultElevation = 3.dp),
    ) {
        Column(modifier = Modifier.fillMaxWidth()) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(4f / 3f)
                    .background(StoryKidsColors.SunSoft),
            ) {
                if (!story.coverImage.isNullOrBlank()) {
                    AsyncImage(
                        model = "file:///android_asset/${story.coverImage.trimStart('/')}",
                        contentDescription = title,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.fillMaxSize(),
                    )
                } else {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .background(
                                Brush.verticalGradient(
                                    listOf(StoryKidsColors.SunSoft, StoryKidsColors.BgOuter)
                                )
                            )
                            .padding(18.dp),
                    ) {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Surface(
                                color = StoryKidsColors.Surface,
                                shape = RoundedCornerShape(999.dp),
                            ) {
                                Text(
                                    text = "🎨 ${ui.storyboardPromptsBadge}",
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = StoryKidsColors.SunDeep,
                                )
                            }
                            Text(
                                text = story.coverPrompt ?: subtitle,
                                maxLines = 5,
                                overflow = TextOverflow.Ellipsis,
                                style = MaterialTheme.typography.bodyMedium,
                                color = StoryKidsColors.Ink,
                            )
                        }
                    }
                }

                if (story.ageGroup.isNotBlank()) {
                    Surface(
                        modifier = Modifier
                            .align(Alignment.TopEnd)
                            .padding(12.dp),
                        color = StoryKidsColors.Ink.copy(alpha = 0.78f),
                        shape = RoundedCornerShape(999.dp),
                    ) {
                        Text(
                            text = ui.ages(story.ageGroup),
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                            color = Color.White,
                            fontWeight = FontWeight.Bold,
                            fontSize = 12.sp,
                        )
                    }
                }
            }

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleLarge,
                    color = StoryKidsColors.Ink,
                )
                if (subtitle.isNotBlank()) {
                    Text(
                        text = subtitle,
                        style = MaterialTheme.typography.bodyMedium,
                        color = StoryKidsColors.Muted,
                        maxLines = 3,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                Spacer(modifier = Modifier.height(2.dp))

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    FlowRow(
                        modifier = Modifier.weight(1f),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        MetaChip(ui.scenesCount(story.sceneCount))
                        story.languages.forEach { l -> MetaChip(l.native) }
                    }

                    Text(
                        text = "${ui.readListen} →",
                        modifier = Modifier.padding(start = 8.dp),
                        color = StoryKidsColors.SunDeep,
                        fontWeight = FontWeight.ExtraBold,
                        fontSize = 14.sp,
                    )
                }
            }
        }
    }
}

@Composable
private fun MetaChip(text: String) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(999.dp))
            .background(StoryKidsColors.PillTrack)
            .padding(horizontal = 10.dp, vertical = 4.dp),
    ) {
        Text(
            text = text,
            color = StoryKidsColors.PillInk,
            fontSize = 11.sp,
            fontWeight = FontWeight.Bold,
        )
    }
}

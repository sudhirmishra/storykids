package com.storykids.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.storykids.app.data.FeaturedWord
import com.storykids.app.ui.StoryKidsUiState
import com.storykids.app.ui.components.LanguagePills
import com.storykids.app.ui.theme.StoryKidsColors

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun FinishScreen(
    uiState: StoryKidsUiState,
    onTapExplorerWord: (FeaturedWord) -> Unit,
    onSelectLanguage: (String) -> Unit,
    onReadAgain: () -> Unit,
    onMoreStories: () -> Unit,
) {
    val story = uiState.story ?: return
    val ui = uiState.uiStrings
    val trans = story.translationFor(uiState.lang)
    val featuredWords = story.featuredWords[uiState.lang].orEmpty()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(StoryKidsColors.BgApp)
            .statusBarsPadding()
            .navigationBarsPadding()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp, vertical = 20.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(26.dp),
            color = StoryKidsColors.Surface,
            border = BorderStroke(1.dp, StoryKidsColors.Border),
            shadowElevation = 4.dp,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(22.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Text(text = "✨ 🌟 ✨", fontSize = 32.sp)

                Text(
                    text = ui.greatJob,
                    style = MaterialTheme.typography.headlineMedium,
                    textAlign = TextAlign.Center,
                )

                if (!trans?.title.isNullOrBlank()) {
                    Text(
                        text = trans?.title.orEmpty(),
                        style = MaterialTheme.typography.titleMedium,
                        color = StoryKidsColors.SunDeep,
                        textAlign = TextAlign.Center,
                    )
                }

                if (!trans?.moral.isNullOrBlank()) {
                    Surface(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        color = StoryKidsColors.SunSoft,
                        border = BorderStroke(1.dp, StoryKidsColors.Sun.copy(alpha = 0.45f)),
                    ) {
                        Column(
                            modifier = Modifier.padding(16.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Text(
                                text = ui.storyMoral.uppercase(),
                                fontSize = 11.sp,
                                fontWeight = FontWeight.ExtraBold,
                                color = StoryKidsColors.SunDeep,
                                letterSpacing = 0.8.sp,
                            )
                            Text(
                                text = trans?.moral.orEmpty(),
                                style = MaterialTheme.typography.bodyLarge,
                                textAlign = TextAlign.Center,
                                color = StoryKidsColors.Ink,
                            )
                        }
                    }
                }

                if (featuredWords.isNotEmpty()) {
                    Column(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Text(
                            text = ui.wordExplorer,
                            style = MaterialTheme.typography.titleMedium,
                            textAlign = TextAlign.Center,
                        )
                        FlowRow(
                            horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            featuredWords.forEach { item ->
                                val isPlaying = uiState.playingExplorerWord == item.word
                                Surface(
                                    onClick = { onTapExplorerWord(item) },
                                    shape = RoundedCornerShape(999.dp),
                                    color = if (isPlaying) StoryKidsColors.TapBg else StoryKidsColors.BgApp,
                                    border = BorderStroke(
                                        1.2.dp,
                                        if (isPlaying) StoryKidsColors.Teal else StoryKidsColors.Border,
                                    ),
                                ) {
                                    Text(
                                        text = "🔊 ${item.word}",
                                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 9.dp),
                                        fontWeight = FontWeight.Bold,
                                        fontSize = 14.sp,
                                        color = if (isPlaying) StoryKidsColors.TapInk else StoryKidsColors.Ink,
                                    )
                                }
                            }
                        }
                    }
                }

                if (story.languages.size > 1) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Text(
                            text = ui.tryAnotherLang,
                            style = MaterialTheme.typography.bodyMedium,
                            textAlign = TextAlign.Center,
                        )
                        LanguagePills(
                            languages = story.languages,
                            selectedCode = uiState.lang,
                            onSelect = onSelectLanguage,
                        )
                    }
                }

                Spacer(modifier = Modifier.height(4.dp))

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    OutlinedButton(
                        onClick = onReadAgain,
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.5.dp, StoryKidsColors.Border),
                    ) {
                        Text(
                            text = ui.readAgain,
                            color = StoryKidsColors.Ink,
                            fontWeight = FontWeight.ExtraBold,
                            modifier = Modifier.padding(vertical = 4.dp),
                        )
                    }

                    Button(
                        onClick = onMoreStories,
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(16.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = StoryKidsColors.Sun,
                            contentColor = Color.White,
                        ),
                    ) {
                        Text(
                            text = ui.moreStories,
                            fontWeight = FontWeight.ExtraBold,
                            modifier = Modifier.padding(vertical = 4.dp),
                        )
                    }
                }
            }
        }
    }
}

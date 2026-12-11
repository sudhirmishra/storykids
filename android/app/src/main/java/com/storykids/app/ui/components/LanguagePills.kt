package com.storykids.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.storykids.app.data.LanguageInfo
import com.storykids.app.ui.theme.StoryKidsColors

@Composable
fun LanguagePills(
    languages: List<LanguageInfo>,
    selectedCode: String,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier,
    compact: Boolean = false,
) {
    if (languages.isEmpty()) return

    Row(
        modifier = modifier
            .clip(RoundedCornerShape(999.dp))
            .background(StoryKidsColors.PillTrack)
            .padding(3.dp),
        horizontalArrangement = Arrangement.spacedBy(2.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        languages.forEach { lang ->
            val selected = lang.code == selectedCode
            val label = if (compact) lang.short else lang.pillLabel
            Box(
                modifier = Modifier
                    .clip(RoundedCornerShape(999.dp))
                    .background(if (selected) StoryKidsColors.Sun else Color.Transparent)
                    .clickable { onSelect(lang.code) }
                    .padding(
                        horizontal = if (compact) 10.dp else 12.dp,
                        vertical = if (compact) 5.dp else 6.dp,
                    ),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    text = label,
                    color = if (selected) Color.White else StoryKidsColors.PillInk,
                    fontWeight = FontWeight.ExtraBold,
                    fontSize = if (compact) 12.sp else 13.sp,
                    maxLines = 1,
                )
            }
        }
    }
}

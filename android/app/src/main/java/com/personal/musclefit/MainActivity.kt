package com.personal.musclefit

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.draw.clip
import androidx.compose.ui.Alignment
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import io.github.sceneview.Scene
import io.github.sceneview.rememberEngine
import io.github.sceneview.rememberModelLoader
import io.github.sceneview.rememberNodes
import io.github.sceneview.node.ModelNode

private val exercises = listOf("Push-up", "Floor press", "Biceps curl", "Hammer curl", "Alternating curl", "Crunch", "Leg raise", "Lateral raise", "Shoulder press", "Front raise", "Bent-over row", "Goblet squat", "Calf raise", "Glute bridge")
private fun slug(name: String) = name.lowercase(java.util.Locale.ROOT).replace(' ', '-')

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("workouts", MODE_PRIVATE)
        val available = assets.list("models")?.toSet().orEmpty()
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF76DDB1), background = Color(0xFF101719), surface = Color(0xFF142023))) {
                var selected by rememberSaveable { mutableStateOf(exercises.first()) }
                var reps by rememberSaveable { mutableIntStateOf(10) }
                var total by remember { mutableIntStateOf(prefs.getInt("sets", 0)) }
                var anatomy by rememberSaveable { mutableStateOf(true) }
                var reset by remember { mutableIntStateOf(0) }
                var playing by rememberSaveable { mutableStateOf(true) }
                var menu by remember { mutableStateOf(false) }
                var pilot by rememberSaveable { mutableStateOf("mpfb-pilot.glb" in available) }
                var motion by rememberSaveable { mutableStateOf("mpfb-pilot") }
                var slow by rememberSaveable { mutableStateOf(false) }
                var region by rememberSaveable { mutableStateOf(false) }
                val motions = listOf("mpfb-pilot" to "Curl", "mpfb-alternating" to "Alternating", "mpfb-lateral" to "Lateral", "mpfb-front" to "Front", "mpfb-press" to "Press", "mpfb-squat" to "Squat")
                val pilotAvailable = "mpfb-pilot.glb" in available
                val curlModel = when {
                    region && slow -> "mpfb-curl-muscles-slow.glb"
                    region -> "mpfb-curl-muscles.glb"
                    slow -> "mpfb-curl-slow.glb"
                    else -> "mpfb-pilot.glb"
                }
                val studioFile = if (motion == "mpfb-pilot" && curlModel in available) curlModel else "$motion.glb"
                val filename = if (pilot && pilotAvailable) studioFile
                    else slug(selected) + (if (anatomy) "-anatomy" else "-studio") + ".glb"
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing).padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically) {
                            Text("MuscleFit", style = MaterialTheme.typography.headlineSmall)
                            Text("ATHLETE PREVIEW", color = MaterialTheme.colorScheme.primary,
                                style = MaterialTheme.typography.labelSmall)
                        }
                        if (pilotAvailable) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            FilterChip(selected = !pilot, onClick = { pilot = false; reset++ }, label = { Text("Exercises") })
                            FilterChip(selected = pilot, onClick = { pilot = true; reset++ }, label = { Text("3D Studio") })
                        }
                        if (!pilot) {
                        Box {
                            OutlinedButton(onClick = { menu = true }, modifier = Modifier.fillMaxWidth()) { Text("Choose exercise: $selected  ▾") }
                            DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                                exercises.forEach { name ->
                                    DropdownMenuItem(text = { Text(name) }, onClick = { selected = name; menu = false; reset++ })
                                }
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            FilterChip(selected = anatomy, onClick = { anatomy = true }, label = { Text("Anatomy") })
                            FilterChip(selected = !anatomy, onClick = { anatomy = false }, label = { Text("Studio") })
                        }
                        Text(selected, style = MaterialTheme.typography.titleLarge)
                        if (anatomy) Text("Red: primary • Orange: secondary", style = MaterialTheme.typography.bodySmall)
                        } else {
                            Text(when (motion) {
                                "mpfb-pilot" -> "Dumbbell Curl"
                                "mpfb-alternating" -> "Alternating Dumbbell Curl"
                                "mpfb-lateral" -> "Dumbbell Lateral Raise"
                                "mpfb-front" -> "Dumbbell Front Raise"
                                "mpfb-press" -> "Dumbbell Shoulder Press"
                                else -> "Bodyweight Squat"
                            },
                                style = MaterialTheme.typography.titleLarge)
                            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                motions.filter { (id, _) -> "$id.glb" in available }.forEach { (id, label) ->
                                    FilterChip(selected = motion == id, onClick = { motion = id; reset++ }, label = { Text(label) })
                                }
                            }
                            if (motion == "mpfb-pilot") {
                                Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    FilterChip(selected = slow, onClick = { slow = !slow },
                                        label = { Text(if (slow) "Speed: 0.5×" else "Speed: 1×") })
                                    if ("mpfb-curl-muscles.glb" in available) {
                                        FilterChip(selected = region, onClick = { region = !region },
                                            label = { Text("Biceps focus") })
                                    }
                                }
                            }
                            Text(when {
                                motion == "mpfb-pilot" && region -> "Biceps • approximate muscle region"
                                motion == "mpfb-pilot" || motion == "mpfb-alternating" -> "Biceps • Dumbbells"
                                motion == "mpfb-squat" -> "Quads and glutes • No equipment"
                                else -> "Shoulders • Dumbbells"
                            }, style = MaterialTheme.typography.bodySmall)
                        }
                        Box(Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(20.dp))) {
                            if (filename in available) {
                                key(filename, reset, playing) { NativeViewer("models/" + filename, playing, Modifier.fillMaxSize()) }
                            } else {
                                Text("3D model unavailable in this build.", modifier = Modifier.padding(12.dp))
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = { playing = !playing }) { Text(if (playing) "Stop" else "Play") }
                            OutlinedButton(onClick = { reset++ }) { Text("Reset view") }
                        }
                        if (!pilot) { Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = { reps = (reps - 1).coerceAtLeast(1) }) { Text("−") }
                            Text("$reps reps", modifier = Modifier.padding(top = 12.dp))
                            OutlinedButton(onClick = { reps = (reps + 1).coerceAtMost(100) }) { Text("+") }
                            Button(onClick = {
                                total += 1
                                val entry = System.currentTimeMillis().toString() + "|" + selected + "|" + reps
                                prefs.edit().putInt("sets", total).putString("history", prefs.getString("history", "").orEmpty() + entry + "\n").apply()
                            }) { Text("Log set") }
                        }
                        Text("Saved sets: $total") }
                    }
                }
            }
        }
    }
}

@Composable
private fun NativeViewer(path: String, playing: Boolean, modifier: Modifier) {
    val engine = rememberEngine()
    val loader = rememberModelLoader(engine)
    Scene(
        modifier = modifier,
        engine = engine,
        modelLoader = loader,
        childNodes = rememberNodes {
            add(ModelNode(modelInstance = loader.createModelInstance(path), autoAnimate = playing))
        }
    )
}

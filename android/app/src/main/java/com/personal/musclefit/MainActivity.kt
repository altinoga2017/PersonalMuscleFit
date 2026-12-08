package com.personal.musclefit

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import io.github.sceneview.math.Position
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
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF76DDB1))) {
                var selected by rememberSaveable { mutableStateOf(exercises.first()) }
                var reps by rememberSaveable { mutableIntStateOf(10) }
                var total by remember { mutableIntStateOf(prefs.getInt("sets", 0)) }
                var anatomy by rememberSaveable { mutableStateOf(true) }
                var reset by remember { mutableIntStateOf(0) }
                var playing by rememberSaveable { mutableStateOf(true) }
                var menu by remember { mutableStateOf(false) }
                var pilot by rememberSaveable { mutableStateOf(false) }
                var motion by rememberSaveable { mutableStateOf("mpfb-pilot") }
                val motions = listOf("mpfb-pilot" to "Curl", "mpfb-alternating" to "Alternating", "mpfb-lateral" to "Lateral", "mpfb-front" to "Front")
                val pilotAvailable = "mpfb-pilot.glb" in available
                val filename = if (pilot && pilotAvailable) "$motion.glb" else slug(selected) + (if (anatomy) "-anatomy" else "-studio") + ".glb"
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("MuscleFit Native", style = MaterialTheme.typography.headlineMedium)
                        Text("Alpha 08 • offline")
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
                        Text("Red: primary muscles • Orange: secondary muscles")
                        } else {
                            Text("MPFB Defined • motion studio", style = MaterialTheme.typography.titleLarge)
                            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                motions.filter { (id, _) -> "$id.glb" in available }.forEach { (id, label) ->
                                    FilterChip(selected = motion == id, onClick = { motion = id; reset++ }, label = { Text(label) })
                                }
                            }
                            Text("Experimental motion studies • anatomy not validated", style = MaterialTheme.typography.bodySmall)
                        }
                        Box(Modifier.weight(1f).fillMaxWidth()) {
                            if (filename in available) {
                                key(filename, reset, playing) { NativeViewer("models/" + filename, playing, Modifier.fillMaxSize(), pilot && pilotAvailable) }
                            } else {
                                Text("Model not bundled. Run the asset exporter before building.")
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = { playing = !playing }) { Text(if (playing) "Stop / restart" else "Play") }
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
private fun NativeViewer(path: String, playing: Boolean, modifier: Modifier, pilot: Boolean) {
    val engine = rememberEngine()
    val loader = rememberModelLoader(engine)
    Scene(
        modifier = modifier,
        engine = engine,
        modelLoader = loader,
        childNodes = rememberNodes {
            add(ModelNode(modelInstance = loader.createModelInstance(path), scaleToUnits = if (pilot) 1.0f else null, centerOrigin = if (pilot) Position(0f, 0f, 0f) else null, autoAnimate = playing))
        }
    )
}

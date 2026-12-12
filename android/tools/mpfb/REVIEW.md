# Athlete Studio visual review

## Reference bar

- [JEFIT dumbbell curl](https://www.jefit.com/exercises/1025/dumbbell-one-arm-bicep-curl): make the load visible in the hand, distinguish equipment from target muscle, and show a controlled lowering.
- [Muscle & Motion arm guide](https://www.muscleandmotion.com/blog/the-ultimate-guide-to-building-strong-impressive-arms/): distinguish the muscle being taught from the character illustrating the motion. Studio Biceps Focus remains a surface region, not an anatomical muscle model.

The MPFB character uses its existing licensed base and rig. New gym props, sculpt and color are generated in this repository. No reference app assets are bundled.

## Checks before asking for phone review

1. Compare start and peak from front and 45° for Curl, Press and Squat. Look for handle contact, unobstructed elbows and feet meeting the floor.
2. Validate all nine GLB files, including wrist parenting on the eight weighted variants; Squat is explicitly unweighted.
3. Check the Android build, lint, signature and isolated APK package. Alpha 12 is a separate preview, not an upgrade for existing data.
4. On phone: open Studio, try Curl with Biceps Focus and 0.5× together, orbit and watch the full repeat, then try Press. Check for clipping or poor contrast. Other legacy exercises and anatomy mode are unchanged, and motion is not trainer-certified.

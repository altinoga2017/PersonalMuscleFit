# Body V2 — research and controlled preview

## Decision (provisional)
Keep the existing rig/topology as the control and produce a local sculpt/mask experiment first. No third-party binary has been admitted. The existing FormLab mesh is MakeHuman-derived CC0 (see root README and asset notice). MPFB is the preferred editable source for a genuinely new base, pending visual and deformation tests. Do not mark G1 passed from catalog images.

| Candidate | License evidence | Limitation |
|---|---|---|
| MPFB core assets | https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md | Same mesh family; requires custom sculpt, rig and comparative render |
| Mint Athletic Male Base Mesh | https://mint.gg/free-3d-models/athletic-male-base-mesh | Publisher claims CC0; static; provenance and geometry not independently audited |
| Mint Realistic Muscular Man | https://mint.gg/free-3d-models/realistic-muscular-man | Publisher claims CC0; static; reported non-manifold edges |
| Z-Anatomy | https://github.com/Z-Anatomy/Models-of-human-anatomy/blob/master/License.txt | CC BY-SA 4.0; reference only; no geometry copied |

## Preview A
Existing topology and weights retained; increase bounded anterior torso relief, sharpen existing muscle masks, adjust neutral material roughness. This is not a replacement model, anatomical segmentation, new rig, or corrective morphs. Android export alone opts in. Separate application ID permits side-by-side comparison without deleting old workouts.

## Gate G1
Capture uncolored front/side/back and compare silhouette with alpha02. Inspect shoulder, elbow, hip and knee deformation in push-up, curl and squat. Reject any visible clipping, distorted joints or muscle boundaries crossing unrelated muscle regions. Inspect actual replacement mesh before choosing it: topology, normals, skeleton, weights, license, neutral and bent poses. Record reviewer results. G1 remains open.

## Subsequent work
BODY-05 through BODY-10: replacement or professionally sculpted base, rig and weights, corrective poses, GLB checks. Then MUS and ANM work. Do not promote preview to stable until accepted.

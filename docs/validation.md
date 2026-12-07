# Validation and deployment

CI builds STEP, GLB and HTML from source on every pull request. Artifacts are available from the CAD build workflow. To publish the main branch, set Settings → Pages → Build and deployment → Source to GitHub Actions. The deployment job runs only after the build succeeds.

Coordinate convention: X is crankshaft axis, Z is cylinder axis. With crank angle a, crank rotation is -a about X; rod rotation must point its local +Z axis from the crank pin toward the wrist pin. At nonzero crank angle the CAD pose function and viewer use the same convention: positive lateral crank pin displacement requires positive rod rotation about X, because +Z rotates toward -Y.

Export smoke tests establish parseability and gross size only; they do not establish mechanical clearance, casting accuracy or OEM tolerances. Browser rendering is not yet tested in CI.

# Night Ferry · offline evaluation check

The [original demo](publisher/Docking_Test.html) stays untouched. This companion exercise checks whether visible contact is measured independently of the proposed repair. It uses invented sprites and four built-in rules. No model, customer package or license is evaluated.

Run from the project root with a fresh output directory.

~~~sh
python3 -B -m studio.ferry_audit --out private/ferry-check
python3 -B private/ferry-check/solver/crossing.py
python3 -B -m studio.ferry_audit --verify private/ferry-check
~~~

The solver folder contains the original code, two sprite exports, layout, input and task. The sample replay prints the final scene, where H is hull, P is pier and ~ is water. Keep a separate working copy if experimenting. Run only the untouched solver created by the trusted build.

The reviewer folder contains the held-out exports, comparison rules, control record, file manifest and both run receipts. Keep that folder and the installed grader outside any solver workspace. The verifier compares every artifact with the installed fixture and rejects changed or unexpected files without running code from the bundle. Hashes bind the receipt to a version and contents. They provide no proof of reviewer identity.

The grader reads the pier from the initial raster and scans rendered hull pixels each tick. First contact must occur at tick 60 with zero overlap or gap. The original rule and the four-pixel adjustment each pass one of five checks. A 51-pixel shortcut passes three, then stops six pixels short and five pixels long on two equal-size exports with the same left padding. The reference repair passes all five twice. A separate westbound replay must retain its pinned frame digest.

A verified result establishes reproducibility of this synthetic exercise only. No operator outcome, rights decision or approval is created.

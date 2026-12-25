# Impact Predictor
![CI](https://github.com/AvniChaudhary12/impact-predictor/actions/workflows/impact.yml/badge.svg)

Predicts which Python functions will behave differently after a code change,
so they can be tested first.

## How it works
1. Builds a call graph and finds the functions affected by a change.
2. Generates test inputs with a local LLM and boundary values from the code.
3. Plants small bugs (mutants) and records which functions change behaviour.
4. Trains a random forest on that data and compares it with a distance rule.

## Results (222 rows, 5 small projects, leave-one-project-out)
| Method        | AUC  |
|---------------|------|
| Random order  | 0.50 |
| Distance rule | 0.76 |
| ML model      | 0.79 |

The 95% range for (ML - rule) is -0.03 to +0.08, so the improvement is
not yet statistically significant.

![Results](results.png)

## Limitations
- Small, hand-written example projects.
- Only top-level functions are analysed.
- A "same" result means no difference was found, not that the code is safe.

## Run
    python collect.py
    python train.py
    python report.py

## Dashboard
    python -m streamlit run dashboard.py

Needs Ollama running with the model `qwen2.5-coder:1.5b`.

## Real project test
Run on python-slugify (v6.1.2 to v8.0.4). It found changed functions and their
callers, and exposed a missed case (calls made outside any function), now fixed.
Ranking accuracy on real code has not been evaluated.

## Further limitations
- Calls on object variables (`cart.total()`) are not linked.
- Ranking and verification cover top-level functions only, not class methods.

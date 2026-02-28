# 🌍 Country Recommendation — Personalization Questionnaire & Scoring Algorithm

This document defines:

- An **indirect personal questionnaire**
- A **weight adjustment system**
- A **final scoring algorithm**
- A **missing data strategy**

All country metrics are assumed to be normalized to **0–100 (higher = better)**.

---

# 🎯 Metrics Used

1. economic  
2. cost  
3. housing  
4. safety  
5. healthcare  
6. education  
7. environment  
8. climate  
9. mobility  
10. tax  

---

# 🧠 Weight Initialization

Start with equal weights:

```python
weights = {
  "economic": 1.0,
  "cost": 1.0,
  "housing": 1.0,
  "safety": 1.0,
  "healthcare": 1.0,
  "education": 1.0,
  "environment": 1.0,
  "climate": 1.0,
  "mobility": 1.0,
  "tax": 1.0
}

🧭 Questionnaire
Q1. Which best describes your current life stage?

Student

Early career professional

Established professional

Retired

if answer == "Student":
    weights["education"] *= 1.35
    weights["cost"] *= 1.25
    weights["housing"] *= 1.15
    weights["tax"] *= 0.85

elif answer == "Early career professional":
    weights["economic"] *= 1.30
    weights["tax"] *= 1.15
    weights["mobility"] *= 1.15

elif answer == "Established professional":
    weights["economic"] *= 1.25
    weights["tax"] *= 1.25
    weights["healthcare"] *= 1.10

elif answer == "Retired":
    weights["healthcare"] *= 1.40
    weights["environment"] *= 1.25
    weights["climate"] *= 1.25
    weights["economic"] *= 0.80


Q2. What is your family situation?
Single

Married/Partnered, no children

Have young children (0–12)

Have teenagers (13–18)

if answer == "Single":
    weights["economic"] *= 1.15
    weights["mobility"] *= 1.15
    weights["tax"] *= 1.20

elif answer == "Married/Partnered, no children":
    weights["housing"] *= 1.15
    weights["safety"] *= 1.10

elif answer == "Have young children (0–12)":
    weights["safety"] *= 1.35
    weights["education"] *= 1.40
    weights["healthcare"] *= 1.25
    weights["housing"] *= 1.25
    weights["tax"] *= 0.90

elif answer == "Have teenagers (13–18)":
    weights["education"] *= 1.35
    weights["safety"] *= 1.25
    weights["housing"] *= 1.20

Q3. How sensitive are you to your monthly budget?
Not concerned

Somewhat careful

Very budget-conscious

if answer == "Not concerned":
    weights["cost"] *= 0.80
    weights["housing"] *= 0.85

elif answer == "Somewhat careful":
    weights["cost"] *= 1.15
    weights["housing"] *= 1.15

elif answer == "Very budget-conscious":
    weights["cost"] *= 1.35
    weights["housing"] *= 1.35


Q4. How important is career growth in the next 5 years?
Not important

Moderately important

Very important

if answer == "Not important":
    weights["economic"] *= 0.75

elif answer == "Moderately important":
    weights["economic"] *= 1.15
    weights["mobility"] *= 1.10

elif answer == "Very important":
    weights["economic"] *= 1.40
    weights["mobility"] *= 1.20
    weights["tax"] *= 1.15

Q5. What kind of daily environment do you prefer?
Quiet and relaxed

Balanced

Vibrant and busy

if answer == "Quiet and relaxed":
    weights["environment"] *= 1.25
    weights["climate"] *= 1.15
    weights["mobility"] *= 0.90

elif answer == "Balanced":
    pass

elif answer == "Vibrant and busy":
    weights["mobility"] *= 1.25
    weights["economic"] *= 1.10
    weights["environment"] *= 0.90

Q6. How often do you expect to travel internationally?
Rarely

A few times per year

Frequently

if answer == "Rarely":
    weights["mobility"] *= 0.85

elif answer == "A few times per year":
    weights["mobility"] *= 1.15

elif answer == "Frequently":
    weights["mobility"] *= 1.35

Q7. How often do you expect to use healthcare services?
Rarely

Occasionally

Frequently

if answer == "Rarely":
    weights["healthcare"] *= 0.85

elif answer == "Occasionally":
    weights["healthcare"] *= 1.10

elif answer == "Frequently":
    weights["healthcare"] *= 1.40

⚙️ Weight Finalization

Step 1 — Clamp weights
def clamp(x, lo, hi):
    return max(lo, min(hi, x))

for k in weights:
    weights[k] = clamp(weights[k], 0.5, 2.0)

Step 2 — Normalize weights
total = sum(weights.values())
for k in weights:
    weights[k] /= total

After this, weights sum to 1.0.

Step 1 — Missing data handling
For each country metric:
def resolve_metric(value, regional_avg, global_avg):
    if value is not None:
        return value, False
    elif regional_avg is not None:
        return regional_avg, True
    else:
        return global_avg, True

Track how many metrics were missing.

Step 2 — Confidence multiplier
missing_ratio = missing_metrics / total_metrics
confidence_multiplier = 1 - (missing_ratio * 0.15)
confidence_multiplier = max(0.85, confidence_multiplier)

Step 3 — Weighted score
score = (
    economic * weights["economic"] +
    cost * weights["cost"] +
    housing * weights["housing"] +
    safety * weights["safety"] +
    healthcare * weights["healthcare"] +
    education * weights["education"] +
    environment * weights["environment"] +
    climate * weights["climate"] +
    mobility * weights["mobility"] +
    tax * weights["tax"]
)

Step 4 — Final score
final_score = score * confidence_multiplier
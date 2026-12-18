# Local benchmark report

2026-12-18T15:38:26.692998+00:00

| Approach | Accuracy | Precision | Recall | F1 | False-positive rate | Mean latency (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Static checks | 50.0% | 50.0% | 40.0% | 44.4% | 40.0% | 0.23 |
| Local rules, no memory | 50.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.14 |
| Local rules + memory | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 1.55 |

**Limitations:** Ten controlled checks across five toy contract types, balanced passing/failing. Memory learned a verified correction for each contract and assessed a distinct value and a valid control. Static check flags any matching signal; local rules flag high/critical only. This is a small mechanics test, not an independent external or live Hindsight/Groq benchmark. No evidence of production accuracy. Latency is machine-dependent.

Live cloud benchmark: NOT RUN (credentials absent).

# AquaTrace docs folder

```
docs/
  SRS.md                 <- put the exported SRS here (see below)
  diagrams/              <- architecture, DFD, use case, ER, schedule (SVG + PNG + sources)
  dataset_inventory.md   <- created by the validation module
  decisions.md           <- supervisor decisions (units, thresholds, rainfall source)
```

## Add the SRS (one manual step)
1. Open the SRS document in Claude and download it as Markdown (use the share/export menu; Word or PDF are also available).
2. Save it as `docs/SRS.md` (keep a PDF copy in `docs/SRS.pdf` for submission).
3. The SRS refers to Figures 1-8 by number; the matching image files are listed in `docs/diagrams/README.md`. If your Markdown export does not carry the figures, they are only in `docs/diagrams/`, which is the intended source for building the system.

## Rule for the coding agent
`.agents/rules/architecture.md` tells the agent to read `docs/diagrams/README.md` and the SVG/PNG files before building any module.

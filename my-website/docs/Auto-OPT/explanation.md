---
tags:
  - Foundation-AI
title: "Auto-OPT: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for Auto-OPT. This is an entry point for AutoDL. This service automates the development of deep learning pipelines through optimization proceses…"
---
# Explanation

<!--
Conceptual / "why and how it works". (Diátaxis: explanation)

What can be included:
- High-level overview of core concepts and principles.
- How the system works and why specific design choices were made.
- Diagrams, flowcharts, or illustrations.
- Background to help users grasp the project's design and architecture.
- Suggested readings or further resources.
-->

The AutoOpt framework generates deep learning pipelines through optimizaiton processes. The optimization process is used to update the parameters that define the data preprocessing, aritifical neural network structure, and artirifical neural network training. This is accomplished by initializing a randomly selected starting point evaluating the performance of that starting point and moving in the direction/directions that improve the performance of the initial starting point. To accelerate this process high performance computing systems are utilized to reduce the wait time for evaluating network parameters.

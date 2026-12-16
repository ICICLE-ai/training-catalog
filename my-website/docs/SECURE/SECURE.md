---
tags:
  - CI4AI
  - Software
  - Release 2026-12
---
# S.E.C.U.R.E. Privacy participant server

Dataset storage, privacy tooling (differential privacy, location privacy, k-anonymity), local model training for collaborative learning, and membership-inference risk analysis. It is one of the four services of S.E.C.U.R.E. Privacy, Secure Exchange, Compliance, Understanding & Risk Evaluation: a domain-agnostic collaborative machine learning platform where researchers analyze data and train models together with privacy-preserving features.

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/secure-privacy-participant-server)
[![License: BSD_3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-yellow.svg)](https://opensource.org/licenses/BSD-3-Clause)

</div>



## References

S.E.C.U.R.E. Privacy is split into four services, each in its own repository:

- [S.E.C.U.R.E. Privacy Frontend](https://github.com/ICICLE-ai/secure-privacy-frontend)
- [S.E.C.U.R.E. Privacy App Server](https://github.com/ICICLE-ai/secure-privacy-app-server)
- [S.E.C.U.R.E. Privacy Participant Server](https://github.com/ICICLE-ai/secure-privacy-participant-server) (this repository)
- [S.E.C.U.R.E. Privacy Param Server](https://github.com/ICICLE-ai/secure-privacy-param-server)

Related resources:

- [ICICLE CI/CD templates](https://github.com/ICICLE-ai/cicd-templates/wiki), which build and deploy each service
- [Tapis](https://tapis.readthedocs.io/), which provides login (OAuth2) and the pods the services run in
- [Adversarial Robustness Toolbox](https://adversarial-robustness-toolbox.readthedocs.io/), used for membership-inference risk analysis

Key terms:

- **Differential privacy**: adding calibrated random noise to data so that no single record can be singled out.
- **Geo-indistinguishability**: differential privacy for locations; a point is moved by a random distance so nearby places look alike.
- **k-anonymity**: every combination of identifying attributes is shared by at least *k* records.
- **Collaborative (federated) learning**: each participant trains on their own data, and only model weights are combined.
- **Membership inference attack**: guessing from a model's outputs whether a record was in its training data.

## Acknowledgements

This research was also supported in part by the National Science Foundation (NSF) under award 2112533, and by the United States Department of Agriculture (USDA) under grant number NR233A750004G019.

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue reporting

Report bugs and request features in [GitHub Issues](https://github.com/ICICLE-ai/secure-privacy-participant-server/issues).

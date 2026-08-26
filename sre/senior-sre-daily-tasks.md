# Senior SRE Daily Tasks

## Summary

This note summarizes the day-to-day responsibilities of a Senior Site Reliability Engineer working in a product-based company. The role focuses on supporting developer teams with infrastructure, CI/CD, production issues, observability, security, platform migrations, and cloud cost optimization.

## High-Level Architecture

Developer code → GitLab CI → Build/Test/Security → Docker/Helm → ECR → Argo CD → EKS → Prometheus/Grafana/Loki

## Core Responsibilities

### CI/CD Troubleshooting

Developers push code to GitLab, which triggers CI pipelines. SREs troubleshoot failures across multiple stages:

- EKS/platform health checks
- Dockerfile and Kubernetes manifest validation
- Snyk security scans
- Maven builds
- Docker image builds
- Helm chart packaging
- ECR image publishing
- Deployment to Dev, QA, and Prod

The same tested artifact/version is promoted across environments rather than rebuilt separately in QA and Prod.

### Infrastructure and Deployment

- Applications run on AWS EKS.
- Infrastructure is managed using Terraform.
- GitLab CI is used for continuous integration.
- Argo CD is used for continuous delivery.
- AWS Secrets Manager stores application secrets.
- SREs investigate unhealthy pods, Kubernetes events, manifests, ConfigMaps, StatefulSets, and other deployment resources.

### Production Support

Production deployment or infrastructure failures can become high-priority incidents. SREs use GitLab logs, Argo CD, Kubernetes data, AWS resources, and application logs to determine whether the issue is related to infrastructure or application code.

### Observability

Prometheus/Mimir is used as the metrics backend, while Grafana is used for dashboards and alerting.

Typical monitored signals include:

- CPU utilization
- Memory utilization
- Container/replica count
- HTTP 4xx/5xx errors
- API request volume
- JVM heap and Java runtime metrics

Alerts can be created for conditions such as memory usage above 95% or container count dropping below a required threshold.

### Security and Vulnerability Management

- Snyk is used for SAST and dependency/container vulnerability scanning.
- Java dependencies in `pom.xml` are an important scan target.
- Application-code vulnerabilities are typically owned by developers.
- Base-image and Docker-related vulnerabilities may be handled by SRE/platform teams.
- Bright Security is used for DAST/web application scanning.

## Tool Migration Projects

| Old Tool | New Tool | Purpose |
|---|---|---|
| Spinnaker | Argo CD | Continuous delivery |
| Datadog | Prometheus/Mimir + Grafana | Metrics and monitoring |
| Sumo Logic | Grafana Loki | Log aggregation |
| Jenkins | GitLab CI | Test jobs |

Reasons for these migrations include lower cost, better security/compliance, and platform consolidation.

## AWS Cost Optimization

Another SRE responsibility is reducing cloud spend, especially around:

- EKS clusters
- S3 buckets
- Other AWS resources

## Key Takeaway

The Senior SRE acts as a bridge between developers and production infrastructure. The goal is to keep the software delivery path reliable, automated, observable, secure, and cost-efficient while troubleshooting failures quickly when something goes wrong.

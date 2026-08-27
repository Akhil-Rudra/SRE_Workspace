# SRE Mock Interview Summary

## Overview

This mock interview focuses on practical Site Reliability Engineering, Cloud Operations, DevOps, AWS, Kubernetes, Terraform, observability, CI/CD, FinOps, and production troubleshooting. The candidate explains prior experience supporting Java Spring Boot/Spring MVC applications deployed to Amazon EKS, troubleshooting Jenkins CI/CD pipelines, monitoring applications with CloudWatch, Grafana, and Prometheus, provisioning AWS infrastructure with Terraform, and working on AWS cost optimization using CloudZero.

## Main Interview Areas Covered

### 1. Resume Walkthrough and Role Responsibilities

The candidate describes responsibilities around:

- Application scalability, reliability, and high availability
- Java Spring Boot and Spring MVC application support
- Amazon EKS
- Jenkins CI/CD troubleshooting
- Docker build and deployment stages
- Monitoring with CloudWatch, Grafana, and Prometheus
- Terraform-based AWS infrastructure provisioning
- FinOps and AWS cost optimization using CloudZero

## 2. Application Architecture

The architecture discussed includes:

- Developers pushing code into Git repositories
- Pull requests and code review
- Automated webhooks triggering Jenkins pipelines
- AWS multi-AZ architecture
- Route 53 receiving user traffic
- Load balancer routing requests
- Public subnets for frontend components
- Private subnets for backend applications and databases
- Internet Gateway, NAT Gateway, and route tables
- Amazon RDS with Multi-AZ enabled
- Route 53 health-check-based routing for resiliency

## 3. Application Repository Responsibilities

The interviewer asks what an SRE or Cloud Operations Engineer changes inside application repositories.

The candidate mentions working with deployment and service files used for application deployment and infrastructure-related configuration.

A stronger interview answer should clearly mention examples such as:

- Kubernetes deployment manifests
- Service manifests
- Helm values
- Dockerfiles
- CI/CD YAML
- Environment configuration
- Resource requests and limits
- Health probes
- Ingress configuration

## 4. GitOps

The interviewer asks what GitOps is and why companies use it.

Key ideas discussed:

- Infrastructure/application configuration stored in Git
- Version history
- Auditing
- Commit history
- Rollback capability

A complete answer should additionally explain that Git is the desired-state source of truth and a controller such as Argo CD or Flux continuously reconciles the actual environment with the desired state.

## 5. CI/CD Pipeline Failure Scenario

### Scenario

A CI/CD pipeline contains seven stages and fails at stage five after stages one through four have already created resources.

### Key takeaway

Resources created during earlier successful stages generally remain unless the pipeline explicitly performs rollback or cleanup.

The interviewer then asks for the first troubleshooting step.

### First troubleshooting action

Check the failed job/stage logs or console output first to identify:

- Exact failing command
- Error message
- Stage where failure occurred
- Agent/runner availability
- Infrastructure or application dependency failures

This applies to Jenkins, GitHub Actions, GitLab CI, or similar tools.

## 6. Kubernetes CrashLoopBackOff

The interviewer asks why a pod enters `CrashLoopBackOff`.

### Core meaning

The container repeatedly starts, crashes, and is restarted by Kubernetes. The restart delay increases over time.

### Troubleshooting approach

Useful commands and checks include:

```bash
kubectl get pods
kubectl describe pod <pod-name>
kubectl logs <pod-name>
kubectl logs <pod-name> --previous
```

Possible causes discussed include:

- Recent deployment issues
- Application bugs
- CPU or memory problems
- Runtime failures

Other common causes worth checking include:

- Bad environment variables
- Missing secrets/config maps
- Failed health probes
- Incorrect startup command
- Dependency/database connectivity failures
- OOMKilled events

## 7. API Latency Troubleshooting

The interviewer provides a scenario where Grafana shows increased API latency.

The candidate initially mentions checking CloudWatch metrics and measuring when the latency increased.

A stronger SRE troubleshooting flow would include correlation across:

- Latency metrics
- Request volume
- Error rate
- CPU and memory
- Pod restarts
- Database latency
- Dependency latency
- Recent deployments
- Logs
- Distributed traces

This is where the three pillars of observability become important:

- Metrics
- Logs
- Traces

## 8. Observability Stack

The candidate discusses:

- AWS CloudWatch for infrastructure/application metrics
- Prometheus as a metrics source
- Grafana for dashboards and visualization

Typical metrics mentioned include:

- CPU
- Memory
- Response time
- Latency

The interviewer later specifically asks about the three pillars of observability, which are:

1. Metrics
2. Logs
3. Traces

## 9. Monitoring an EKS Node Group / Auto Scaling Group

The interviewer asks how to build monitoring for an EKS node group backed by an Auto Scaling Group.

Important components include:

- CloudWatch metrics
- Auto Scaling Group metrics
- CPU or traffic-based thresholds
- Minimum/maximum capacity
- CloudWatch alarms
- SNS topics for notifications

A practical high-level flow:

1. Identify the Auto Scaling Group used by the EKS node group.
2. Enable/inspect CloudWatch metrics.
3. Select useful signals such as CPU, instance health, desired capacity, and network traffic.
4. Create CloudWatch alarms.
5. Configure SNS notification topics.
6. Connect alerts to email, incident tools, or automation.
7. Test alarm conditions and scaling behavior.

## 10. SLI, SLO, and SLA

The interviewer asks for a high-level explanation.

### SLI — Service Level Indicator

A measured reliability signal, for example:

- Availability
- Latency
- Error rate
- Throughput

### SLO — Service Level Objective

A target for an SLI.

Example:

> 99.9% successful requests over a 30-day period.

### SLA — Service Level Agreement

A formal agreement with customers that defines expected service levels and may include business consequences if those commitments are not met.

## 11. Production Incident Example

The candidate describes a production incident where users experienced event-creation failures.

### Symptoms

- Approximately 90-second API latency
- Users received failure responses
- Events were actually being created in the database

### Root cause

A database query was performing a full scan because proper indexing was missing. As data volume increased, query execution time increased significantly.

### Resolution

The database team added the required indexing, reducing query execution time and resolving the user-facing issue.

### Interview value

This is a strong example because it demonstrates:

- Application symptoms
- Backend/database investigation
- Performance bottleneck identification
- Cross-team collaboration
- Root cause remediation

## 12. FinOps / AWS Cost Optimization

The candidate explains using CloudZero to analyze AWS spending.

### Actions described

- Connected AWS accounts to CloudZero
- Tagged resources by owner, service, and environment
- Analyzed cost by resource and ownership
- Identified unnecessary spending

### Examples of optimization opportunities

- Multi-AZ RDS enabled unnecessarily in development/staging
- Oversized RDS storage
- Unused EBS volumes
- Resources kept longer than needed

The candidate also compares CloudZero with AWS Cost Explorer, noting that CloudZero provides deeper attribution and optimization insights.

## 13. Terraform Import

The interviewer asks how to import existing AWS infrastructure into Terraform state.

High-level process:

1. Create matching Terraform resource configuration.
2. Identify the existing cloud resource ID.
3. Run `terraform import`.
4. Run `terraform plan`.
5. Update the Terraform configuration until there is no unintended drift.

Example:

```bash
terraform import aws_instance.example i-0123456789abcdef0
```

## 14. Terraform Dynamic Blocks

The interviewer asks about Terraform dynamic blocks.

The candidate confuses them with state locking.

### Correct concept

A `dynamic` block is used to programmatically generate repeated nested blocks inside a Terraform resource.

Example use cases:

- Security group rules
- Ingress/egress rules
- Listener rules
- Repeated configuration sections

Example:

```hcl
dynamic "ingress" {
  for_each = var.ingress_rules

  content {
    from_port   = ingress.value.from_port
    to_port     = ingress.value.to_port
    protocol    = ingress.value.protocol
    cidr_blocks = ingress.value.cidr_blocks
  }
}
```

## 15. First 30 Days as an SRE

The interviewer asks what should be evaluated during the first 30 days after joining as an SRE.

The candidate mentions reviewing:

- Existing infrastructure
- Architecture and workflows
- Terraform automation
- CI/CD pipelines
- Observability tooling
- Metrics being monitored

A strong 30-day SRE assessment should also include:

- Critical services and dependencies
- SLOs/SLIs
- On-call process
- Incident history
- Runbooks
- Alert quality
- Deployment process
- Known reliability risks
- Capacity and scaling
- Security and access model
- Disaster recovery
- Major technical debt

## Interview Question List

1. Walk me through your resume and your SRE/Cloud Operations responsibilities.
2. Explain the architecture of an application you supported.
3. What changes does an SRE typically make inside an application repository?
4. What is GitOps and why should an organization use it?
5. If a seven-stage pipeline fails at stage five, what happens to resources created in stages one through four?
6. What is the first thing you check when a CI/CD pipeline fails?
7. What does `CrashLoopBackOff` mean?
8. How do you troubleshoot a pod in `CrashLoopBackOff`?
9. How would you investigate increased API latency?
10. Explain your observability stack.
11. How would you monitor an EKS node group/Auto Scaling Group using CloudWatch?
12. Explain SLI, SLO, and SLA.
13. Describe a major production outage you handled.
14. Explain your FinOps/cost optimization experience.
15. What kind of dashboards would you use for AWS cost analysis?
16. How do you import an existing AWS resource into Terraform state?
17. What is a Terraform dynamic block?
18. What are the three pillars of observability?
19. What would you evaluate in your first 30 days after joining as an SRE?
20. What questions would you ask the interviewer at the end?

## Key Preparation Areas From This Interview

The interview strongly suggests focusing preparation on:

- CI/CD troubleshooting
- Kubernetes production debugging
- AWS architecture
- EKS operations
- Observability
- Metrics, logs, and traces
- API latency troubleshooting
- SLI/SLO/SLA
- Terraform
- Terraform import and dynamic blocks
- Production incidents and RCA
- FinOps
- CloudWatch monitoring
- Auto Scaling Groups
- GitOps
- SRE first-30-day thinking

## Overall Takeaway

This is a practical SRE interview rather than a purely theoretical one. Many questions start with a concept and quickly move into a real troubleshooting scenario. Strong answers should therefore follow a pattern of:

**Understand the symptom → check evidence/logs/metrics → isolate the failing layer → identify root cause → remediate → validate → prevent recurrence.**

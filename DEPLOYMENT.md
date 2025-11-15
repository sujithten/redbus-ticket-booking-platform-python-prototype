# RedBus Platform - Deployment Strategy

This document outlines the production deployment strategy for the RedBus Ticket Booking Platform using ArgoCD for GitOps-based continuous deployment.

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Deployment Components](#deployment-components)
3. [Service Deployment Strategy](#service-deployment-strategy)
4. [Consumer Deployment Strategy](#consumer-deployment-strategy)
5. [ArgoCD Configuration](#argocd-configuration)
6. [Rollout Phases](#rollout-phases)
7. [Monitoring & Rollback](#monitoring--rollback)
8. [Best Practices](#best-practices)

## Architecture Overview

The RedBus platform consists of:

### Services (Stateless, Request-Response)
- **Admin Service**: Journey creation, updates, cancellations
- **Journey Search Service**: Bus search, journey details
- **Booking Service**: Seat locking, booking creation, user bookings
- **Location Service**: Location management
- **Bus Service**: Bus management

### Consumers (Event-Driven, Stateful Processing)
- **Journey Search Event Consumer**: Processes journey events, updates cache
- **Booking Event Consumer**: Processes booking events, manages seats

### Infrastructure
- **Kafka**: Event streaming platform
- **Redis**: Distributed caching
- **PostgreSQL**: Primary database
- **ArgoCD**: GitOps deployment orchestrator

## Deployment Components

### Service Pods
- **Type**: Stateless, horizontally scalable
- **Traffic**: Load balanced via Kubernetes Service
- **Strategy**: Canary rollout with gradual traffic increase

### Consumer Pods
- **Type**: Stateful, event-processing workers
- **Traffic**: Kafka consumer groups (partition-based)
- **Strategy**: Dual consumption with gradual migration

## Service Deployment Strategy

### Canary Rollout with ArgoCD Rollouts

Services use a **canary deployment strategy** with gradual traffic shifting:

```
Phase 1: 5% traffic  → New version (canary)
Phase 2: 10% traffic → New version (canary)
Phase 3: 20% traffic → New version (canary)
Phase 4: 50% traffic → New version (canary)
Phase 5: 100% traffic → New version (stable)
```

### Rollout Configuration

#### ArgoCD Rollout Manifest Example

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: journey-search-service
  namespace: redbus-production
spec:
  replicas: 10
  strategy:
    canary:
      # Canary service configuration
      canaryService: journey-search-service-canary
      stableService: journey-search-service-stable
      
      # Traffic routing
      trafficRouting:
        istio:
          virtualService:
            name: journey-search-service-vs
            routes:
            - primary
          destinationRule:
            name: journey-search-service-dr
            canarySubsetName: canary
            stableSubsetName: stable
      
      # Rollout steps
      steps:
      # Phase 1: 5% traffic to canary
      - setWeight: 5
        pause: 
          duration: 5m  # Monitor for 5 minutes
      
      # Phase 2: 10% traffic to canary
      - setWeight: 10
        pause:
          duration: 5m
      
      # Phase 3: 20% traffic to canary
      - setWeight: 20
        pause:
          duration: 10m  # Longer pause for 20%
      
      # Phase 4: 50% traffic to canary
      - setWeight: 50
        pause:
          duration: 10m
      
      # Phase 5: 100% traffic (promote to stable)
      - setWeight: 100
      
      # Analysis templates for automated promotion
      analysis:
        templates:
        - templateName: success-rate
        - templateName: error-rate
        - templateName: latency
        args:
        - name: service-name
          value: journey-search-service
        startingStep: 2  # Start analysis from step 2 (10% traffic)
        successCondition: result[0].successful == true && result[1].successful == true
        failureCondition: result[0].failed == true || result[1].failed == true
      
      # Automatic rollback on failure
      rollbackWindow:
        revisionHistoryLimit: 5
      
      # Anti-affinity for high availability
      antiAffinity:
        preferredDuringSchedulingIgnoredDuringExecution:
        - weight: 100
          podAffinityTerm:
            labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - journey-search-service
            topologyKey: kubernetes.io/hostname

  selector:
    matchLabels:
      app: journey-search-service
  template:
    metadata:
      labels:
        app: journey-search-service
        version: v1.2.0
    spec:
      containers:
      - name: journey-search-service
        image: redbus/journey-search-service:v1.2.0
        ports:
        - containerPort: 8080
          name: http
        env:
        - name: KAFKA_BROKERS
          value: "kafka.redbus:9092"
        - name: REDIS_HOST
          value: "redis.redbus:6379"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 5
```

### Service-Specific Rollout Configurations

#### 1. Admin Service
```yaml
# Lower traffic service - faster rollout
steps:
- setWeight: 10
  pause: {duration: 3m}
- setWeight: 25
  pause: {duration: 5m}
- setWeight: 50
  pause: {duration: 5m}
- setWeight: 100
```

#### 2. Journey Search Service (High Traffic)
```yaml
# High traffic - more cautious rollout
steps:
- setWeight: 5
  pause: {duration: 5m}
- setWeight: 10
  pause: {duration: 5m}
- setWeight: 20
  pause: {duration: 10m}
- setWeight: 50
  pause: {duration: 15m}
- setWeight: 100
```

#### 3. Booking Service (Critical)
```yaml
# Most critical - slowest rollout
steps:
- setWeight: 5
  pause: {duration: 10m}
- setWeight: 10
  pause: {duration: 10m}
- setWeight: 20
  pause: {duration: 15m}
- setWeight: 50
  pause: {duration: 20m}
- setWeight: 100
```

## Consumer Deployment Strategy

### Challenge with Consumers

Consumers are **stateful event processors** that:
- Read from Kafka topics
- Process events idempotently
- Maintain consumer group offsets
- Cannot use simple canary rollout (both versions would process same events if in different consumer groups)

### Recommended Strategy: Canary Validation → Full Switch (0% → 100%)

Since consumers are **idempotent** and Kafka automatically handles partition assignment, we use a **two-phase strategy**:

#### Phase 1: Canary Pods (Verification - Same Consumer Group)
- **Old consumers**: Continue processing normally (write to DB, handle production traffic)
- **New canary consumers**: Deploy 1-2 pods in **same consumer group** for verification
- **Duration**: 2-4 hours
- **Purpose**: Validate new consumer logic with real production events and partition assignments
- **How it works**: Kafka rebalances partitions - some partitions go to old consumers, some to new canary pods
- **Monitoring**: Compare processing rates, error rates, and logic correctness between old and new canary pods
- **Key**: Canary pods process real events but in limited capacity (only assigned partitions)

#### Phase 2: Full Switch (100% New Consumers)
- **Action**: Scale down all old consumers to 0
- **Action**: Scale up all new consumers to full capacity (replace canary pods)
- **Duration**: Immediate switch (Kafka rebalances partitions automatically)
- **Monitoring**: Monitor for 24-48 hours post-switch
- **Rollback**: If issues detected, immediately scale old consumers back up

### Why Canary → Full Switch Works for Consumers

1. **Same Consumer Group**: Canary and old consumers use same group - no duplicate processing
2. **Natural Canary**: Kafka assigns some partitions to canary pods, some to old - natural canary effect
3. **Real Production Validation**: Canary pods process real events from assigned partitions
4. **Clean Switch**: After validation, single switch point (0% → 100%) reduces complexity
5. **Kafka Rebalancing**: Kafka automatically redistributes partitions during switch
6. **Idempotency**: Consumers track processed events, preventing duplicates during rebalance

### Consumer Rollout Configuration (Canary → Full Switch Strategy)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: journey-search-consumer
  namespace: redbus-production
spec:
  replicas: 5
  strategy:
    canary:
      # Canary strategy: Deploy canary pods for verification, then full switch
      canaryService: journey-search-consumer-canary
      stableService: journey-search-consumer-stable
      
      # Canary phase: Deploy 1-2 pods for verification
      steps:
      # Phase 1: Deploy 1 canary pod (20% of partitions will be handled by new version)
      - setCanaryScale:
          replicas: 1
        pause:
          duration: 2h  # Monitor canary pod for 2 hours
      
      # Phase 2: Deploy 2 canary pods (40% of partitions)
      - setCanaryScale:
          replicas: 2
        pause:
          duration: 2h  # Monitor for another 2 hours
      
      # Analysis runs during canary phase
      analysis:
        templates:
        - templateName: consumer-lag
        - templateName: consumer-error-rate
        - templateName: event-processing-rate
        args:
        - name: consumer-group
          value: journey-search-consumer-group
        startingStep: 1  # Start analysis from first canary step
        successCondition: result[0].successful == true && result[1].successful == true && result[2].successful == true
        failureCondition: result[0].failed == true || result[1].failed == true || result[2].failed == true
      
      # After canary validation, promote to full (0% → 100% switch)
      # This happens automatically after canary steps complete
      
      # Anti-affinity for high availability
      antiAffinity:
        preferredDuringSchedulingIgnoredDuringExecution:
        - weight: 100
          podAffinityTerm:
            labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - journey-search-consumer
            topologyKey: kubernetes.io/hostname

  selector:
    matchLabels:
      app: journey-search-consumer
  template:
    metadata:
      labels:
        app: journey-search-consumer
        version: v1.2.0
        consumer-group: journey-search-consumer-group
    spec:
      containers:
      - name: journey-search-consumer
        image: redbus/journey-search-consumer:v1.2.0
        env:
        - name: KAFKA_BROKERS
          value: "kafka.redbus:9092"
        - name: KAFKA_CONSUMER_GROUP
          value: "journey-search-consumer-group"
        - name: KAFKA_TOPICS
          value: "journey_created,journey_updated,journey_cancelled,booking_confirmed"
        - name: SHADOW_MODE
          value: "false"  # Set to "true" for shadow mode
        - name: REDIS_HOST
          value: "redis.redbus:6379"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        # Consumer-specific health checks
        livenessProbe:
          exec:
            command:
            - /bin/sh
            - -c
            - "kafka-consumer-groups --bootstrap-server kafka.redbus:9092 --group journey-search-consumer-group --describe | grep -q 'STATE'"
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          exec:
            command:
            - /bin/sh
            - -c
            - "test -f /tmp/consumer-ready"
          initialDelaySeconds: 30
          periodSeconds: 10
```

### Consumer Deployment Process (Canary → Full Switch)

**Step-by-Step Process:**

1. **Deploy Canary Pods (Verification Phase)**
   ```bash
   # Deploy new version as canary pods (same consumer group)
   kubectl argo rollouts set image journey-search-consumer \
     journey-search-consumer=redbus/journey-search-consumer:v1.2.0 \
     -n redbus-production
   ```
   - Canary pods join the same consumer group as old consumers
   - Kafka rebalances: some partitions go to old consumers, some to canary pods
   - Canary pods process real production events from their assigned partitions

2. **Monitor Canary Pods (2-4 hours)**
   - Compare processing rates (old vs canary)
   - Monitor error rates on canary pods
   - Validate business logic correctness
   - Check consumer lag on canary pods
   - Verify partition assignments
   - Monitor for any anomalies

3. **Manual Promotion (Full Switch - 0% → 100%)**
   ```bash
   # Promote canary to stable (full switch)
   kubectl argo rollouts promote journey-search-consumer -n redbus-production
   ```
   - All old consumers scale down to 0
   - All new consumers scale up to full capacity (replacing canary pods)
   - Kafka automatically rebalances all partitions to new consumers
   - Single clean switch point

4. **Post-Switch Monitoring (24-48 hours)**
   - Monitor consumer lag
   - Check error rates
   - Verify event processing
   - Watch for any anomalies
   - Monitor partition assignments

5. **Rollback (if needed)**
   ```bash
   # Immediate rollback if issues detected
   kubectl argo rollouts undo journey-search-consumer -n redbus-production
   ```
   - Old consumers scale back up
   - New consumers scale down
   - Kafka rebalances back to old consumers

### Why This Strategy Works

- **Canary Validation**: Real production events processed by canary pods before full switch
- **Same Consumer Group**: No duplicate processing - Kafka assigns partitions between old and canary
- **Clean Switch**: Single 0% → 100% switch after validation reduces complexity
- **Natural Canary**: Kafka's partition assignment creates natural canary effect
- **Idempotent**: Consumers track processed events, preventing duplicates during rebalance
- **Kafka-Native**: Leverages Kafka's automatic partition rebalancing
- **Fast Rollback**: Can quickly revert if issues detected

## ArgoCD Configuration

### Application Manifest

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: redbus-services
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/redbus-k8s-manifests
    targetRevision: main
    path: services
  destination:
    server: https://kubernetes.default.svc
    namespace: redbus-production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
    - CreateNamespace=true
    - PrunePropagationPolicy=foreground
    - PruneLast=true
```

### Application Set (Multi-Service)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: redbus-services
  namespace: argocd
spec:
  generators:
  - list:
      elements:
      - name: admin-service
        path: services/admin
      - name: journey-search-service
        path: services/journey-search
      - name: booking-service
        path: services/booking
      - name: location-service
        path: services/location
      - name: bus-service
        path: services/bus
  template:
    metadata:
      name: '{{name}}'
    spec:
      project: default
      source:
        repoURL: https://github.com/your-org/redbus-k8s-manifests
        targetRevision: main
        path: '{{path}}'
      destination:
        server: https://kubernetes.default.svc
        namespace: redbus-production
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
```

## Rollout Phases

### Phase 1: Pre-Deployment (5% Traffic)
- **Duration**: 5 minutes
- **Traffic**: 5% to new version
- **Monitoring**:
  - Error rate < 0.1%
  - P95 latency < 200ms
  - Success rate > 99.9%
- **Actions**: Automated analysis runs

### Phase 2: Early Validation (10% Traffic)
- **Duration**: 5 minutes
- **Traffic**: 10% to new version
- **Monitoring**:
  - Error rate < 0.1%
  - P95 latency < 200ms
  - No increase in 5xx errors
- **Actions**: Continue if metrics pass

### Phase 3: Mid-Stage (20% Traffic)
- **Duration**: 10 minutes
- **Traffic**: 20% to new version
- **Monitoring**:
  - Error rate < 0.1%
  - P95 latency < 200ms
  - Business metrics stable (booking success rate)
- **Actions**: Extended monitoring period

### Phase 4: Majority (50% Traffic)
- **Duration**: 10-15 minutes
- **Traffic**: 50% to new version
- **Monitoring**:
  - All previous metrics
  - Database connection pool health
  - Cache hit rates
- **Actions**: Final validation before full rollout

### Phase 5: Full Rollout (100% Traffic)
- **Duration**: Immediate (no pause)
- **Traffic**: 100% to new version
- **Monitoring**: Continuous for 24 hours
- **Actions**: Old version pods terminated

## Monitoring & Rollback

### Key Metrics to Monitor

#### Services
- **Error Rate**: 4xx/5xx HTTP errors
- **Latency**: P50, P95, P99 response times
- **Throughput**: Requests per second
- **Success Rate**: Successful requests / Total requests
- **Resource Usage**: CPU, memory, network

#### Consumers
- **Consumer Lag**: Messages behind in Kafka
- **Processing Rate**: Events processed per second
- **Error Rate**: Failed event processing
- **Idempotency**: Duplicate event detection
- **Database Writes**: Write success rate

### Automated Rollback Triggers

```yaml
analysis:
  templates:
  - templateName: error-rate
    args:
    - name: service-name
      value: journey-search-service
    - name: error-rate-threshold
      value: "0.5"  # 0.5% error rate threshold
  - templateName: latency
    args:
    - name: service-name
      value: journey-search-service
    - name: latency-threshold
      value: "500"  # 500ms P95 latency threshold
  successCondition: result[0].successful == true && result[1].successful == true
  failureCondition: result[0].failed == true || result[1].failed == true
```

### Manual Rollback

```bash
# Rollback to previous revision
kubectl argo rollouts undo journey-search-service -n redbus-production

# Rollback to specific revision
kubectl argo rollouts undo journey-search-service -n redbus-production --to-revision=3
```

## Best Practices

### 1. Service Deployment
- ✅ Always use canary rollout for services
- ✅ Start with 5% traffic, gradually increase
- ✅ Monitor for at least 5 minutes per phase
- ✅ Use automated analysis for promotion
- ✅ Set up alerts for error rate and latency
- ✅ Test in staging environment first

### 2. Consumer Deployment
- ✅ Deploy canary pods (1-2 pods) in same consumer group for verification
- ✅ Monitor canary pods for 2-4 hours with real production events
- ✅ Single switch from 0% → 100% after canary validation
- ✅ Monitor consumer lag closely during canary and post-switch
- ✅ Ensure idempotency in event processing
- ✅ Use canary strategy with manual promotion
- ✅ Canary pods process real events from assigned partitions
- ✅ Validate canary pods before full switch

### 3. General
- ✅ Deploy during low-traffic windows
- ✅ Have rollback plan ready
- ✅ Monitor for 24 hours post-deployment
- ✅ Use feature flags for risky changes
- ✅ Database migrations separate from code deployment
- ✅ Cache invalidation strategy in place

### 4. Safety Measures
- ✅ Automated health checks
- ✅ Circuit breakers for external dependencies
- ✅ Rate limiting to prevent overload
- ✅ Graceful shutdown handling
- ✅ Connection pooling limits
- ✅ Resource quotas and limits

## Deployment Checklist

### Pre-Deployment
- [ ] Code reviewed and approved
- [ ] Unit tests passing
- [ ] Integration tests passing
- [ ] Staging deployment successful
- [ ] Database migrations ready
- [ ] Rollback plan documented
- [ ] Monitoring dashboards ready
- [ ] Team notified of deployment

### During Deployment
- [ ] ArgoCD sync initiated
- [ ] 5% traffic phase monitoring
- [ ] 10% traffic phase monitoring
- [ ] 20% traffic phase monitoring
- [ ] 50% traffic phase monitoring
- [ ] 100% traffic phase completed
- [ ] All metrics within thresholds

### Post-Deployment
- [ ] Verify all services healthy
- [ ] Verify all consumers processing
- [ ] Check error logs
- [ ] Monitor for 24 hours
- [ ] Update deployment documentation
- [ ] Clean up old resources

## Example Deployment Commands

### View Rollout Status
```bash
kubectl argo rollouts get journey-search-service -n redbus-production
```

### Pause Rollout
```bash
kubectl argo rollouts pause journey-search-service -n redbus-production
```

### Resume Rollout
```bash
kubectl argo rollouts resume journey-search-service -n redbus-production
```

### Promote to Next Step
```bash
kubectl argo rollouts promote journey-search-service -n redbus-production
```

### Abort Rollout
```bash
kubectl argo rollouts abort journey-search-service -n redbus-production
```

## Summary

### Services (5% → 10% → 20% → 50% → 100%)
- Use ArgoCD Rollouts with canary strategy
- Gradual traffic increase with monitoring pauses
- Automated analysis for promotion decisions
- Automatic rollback on failure

### Consumers (Canary Validation → 0% → 100% Full Switch)
- Deploy canary pods (1-2 pods) in same consumer group for verification
- Canary pods process real production events from assigned partitions
- Monitor canary pods for 2-4 hours before full switch
- Single switch from 0% → 100% after canary validation
- Monitor consumer lag and error rates during canary and post-switch
- Canary strategy with manual promotion
- Leverage Kafka's automatic partition rebalancing

This strategy ensures **zero-downtime deployments** with **minimal risk** and **automated safety mechanisms**.

---

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com  
**CV/Resume:** [View CV](https://drive.google.com/file/d/1_OX7wP0wvWeFwBWnLYx-MLnwgtqvviKl/view?usp=sharing)


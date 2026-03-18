# Interview Answers

## 1. "Walk me through the architecture"

The system follows a classic ETL architecture with real-time capabilities. Weather data is extracted from the Open-Meteo API using async HTTP requests, then transformed through pandas-based processing that includes outlier detection using IQR method and null value forward-filling. The clean data is loaded into PostgreSQL via SQLAlchemy with async connection pooling, while a FastAPI backend provides REST endpoints for data access and pipeline management. The React dashboard consumes these APIs to display real-time weather visualizations and system metrics, with Docker Compose orchestrating all services.

## 2. "Why did you keep raw_ingestions separate from weather_records?"

I separated raw_ingestions from weather_records to maintain data lineage and enable debugging. Raw_ingestions stores the complete API response payload exactly as received, which is crucial for troubleshooting data quality issues, reprocessing historical data with different transformation rules, and auditing purposes. Weather_records contains the cleaned, processed data that powers the application, ensuring fast queries and a clean data model. This separation also allows us to implement different retention policies - keeping raw data longer for compliance while optimizing processed data for performance.

## 3. "How does your outlier detection work and how would you improve it?"

The current outlier detection uses the IQR method, flagging values that fall below Q1-1.5*IQR or above Q3+1.5*IQR for temperature and wind_speed columns. This approach is simple and effective for basic anomaly detection but has limitations. I would improve it by implementing statistical process control with moving averages to account for seasonal patterns, adding machine learning-based anomaly detection like Isolation Forest for multivariate outlier detection, and incorporating domain-specific rules (like physically impossible temperature ranges). Additionally, I'd add configurable sensitivity thresholds per city to account for different climate patterns.

## 4. "How would you scale this to 500 cities and 1-minute intervals?"

To scale to 500 cities with 1-minute intervals, I'd implement several architectural improvements. First, I'd replace the current sequential API calls with a connection-pooled async HTTP client implementing exponential backoff and circuit breakers. I'd introduce message queuing with Redis or RabbitMQ to decouple extraction from transformation, allowing horizontal scaling of workers. For the database, I'd implement partitioning by city and time, add read replicas for dashboard queries, and consider time-series databases like TimescaleDB. I'd also add caching layers, implement batch processing for transformations, and use container orchestration with Kubernetes for auto-scaling based on queue depth and system load.

## 5. "What would you add if you had 2 more weeks?"

With 2 more weeks, I'd focus on production readiness and advanced features. First, I'd implement comprehensive monitoring and alerting with Prometheus metrics and Grafana dashboards for pipeline health, data quality metrics, and system performance. Second, I'd add data validation schemas with Pydantic and automated data quality reporting, including trend analysis and anomaly alerts. Third, I'd implement authentication and authorization with JWT tokens and role-based access control. Finally, I'd add automated deployment with CI/CD pipelines, performance benchmarking, and comprehensive error handling with retry mechanisms and dead letter queues for failed API calls.

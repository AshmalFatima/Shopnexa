
pipeline {
    // Jenkins EC2 host
    agent any

    environment {
        MAVEN_OPTS = '-Dmaven.repo.local=/tmp/shopnexa-m2'
        DOCKERHUB_REPO = 'ashmalfatima/shopnexa'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
    }

    stages {

        // Stage 1: Checkout source code from GitHub
        stage('Checkout') {
            steps {
                checkout scm

                echo 'Repository: AshmalFatima/Shopnexa'
                sh 'git branch --show-current'
                echo 'ShopNexa source code checked out successfully.'
            }
        }

        // Stage 2: Build all Maven modules using Docker
        stage('Build') {
            agent {
                docker {
                    image 'maven:3.9.12-eclipse-temurin-21'
                    args '-u 104:109 -v /tmp/shopnexa-m2:/tmp/shopnexa-m2'
                    reuseNode true
                }
            }

            steps {
                sh 'java -version'
                sh 'mvn -version'
                sh 'mvn -B -DskipTests clean package'
            }
        }

        // Stage 3: Execute unit tests
        stage('Unit Tests') {
            agent {
                docker {
                    image 'maven:3.9.12-eclipse-temurin-21'
                    args '-u 104:109 -v /tmp/shopnexa-m2:/tmp/shopnexa-m2'
                    reuseNode true
                }
            }

            steps {
                sh 'mvn -B test'
            }
        }

        // Stage 4: Selenium Functional Testing
        stage('Functional Tests') {

            environment {
                SHOPNEXA_URL = 'http://localhost:3000'
                SELENIUM_REMOTE_URL = 'http://127.0.0.1:4444/wd/hub'
            }

            steps {
                sh '''
                    set -eu

                    mkdir -p test-results/screenshots

                    echo "Starting Selenium Chrome..."

                    docker rm -f shopnexa-selenium >/dev/null 2>&1 || true

                    docker run -d \
                        --name shopnexa-selenium \
                        --network host \
                        --shm-size=2g \
                        selenium/standalone-chrome:latest

                    echo "Waiting for Selenium..."

                    python3 - <<'PY'
import json
import time
import urllib.request

url = "http://127.0.0.1:4444/status"

for attempt in range(60):
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())

        if data.get("value", {}).get("ready"):
            print("Selenium is ready.")
            break

    except Exception:
        pass

    time.sleep(2)

else:
    raise SystemExit("Selenium failed to start within 120 seconds.")
PY

                    echo "Creating Python virtual environment..."

                    python3 -m venv /tmp/shopnexa-functional-venv

                    . /tmp/shopnexa-functional-venv/bin/activate

                    echo "Installing Selenium dependencies..."

                    pip install -r tests/functional/requirements.txt

                    echo "Executing functional tests..."

                    pytest tests/functional/test_shopnexa.py \
                        --junitxml=test-results/functional-results.xml \
                        --html=test-results/functional-report.html \
                        --self-contained-html
                '''
            }

            post {
                always {
                    sh '''
                        docker rm -f shopnexa-selenium >/dev/null 2>&1 || true
                    '''
                }
            }
        }

        // Stage 5: Build, tag and push application images
        stage('Docker Image Creation and Push') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu

                        # Log out even if an image build or push fails.
                        trap 'docker logout >/dev/null 2>&1 || true' EXIT

                        # Authenticate with Docker Hub.
                        echo "$DOCKERHUB_TOKEN" | docker login \
                            --username "$DOCKERHUB_USERNAME" \
                            --password-stdin

                        # Build and push an individual backend service.
                        build_and_push_backend() {
                            DOCKERFILE="$1"
                            SERVICE="$2"

                            echo "Building $SERVICE..."

                            docker build \
                                -f "docker/Dockerfiles/$DOCKERFILE.Dockerfile" \
                                -t "$DOCKERHUB_REPO:$SERVICE-$BUILD_NUMBER" \
                                -t "$DOCKERHUB_REPO:$SERVICE-latest" \
                                .

                            docker push "$DOCKERHUB_REPO:$SERVICE-$BUILD_NUMBER"
                            docker push "$DOCKERHUB_REPO:$SERVICE-latest"
                        }

                        # Six backend microservices.
                        build_and_push_backend auth-service auth-service
                        build_and_push_backend product-service product-service
                        build_and_push_backend order-service order-service
                        build_and_push_backend payment-service payment-service
                        build_and_push_backend notification-service notification-service
                        build_and_push_backend api-gateway api-gateway

                        # Build and push frontend.
                        echo "Building frontend..."

                        docker build \
                            -f frontend/Dockerfile \
                            -t "$DOCKERHUB_REPO:frontend-$BUILD_NUMBER" \
                            -t "$DOCKERHUB_REPO:frontend-latest" \
                            .

                        docker push "$DOCKERHUB_REPO:frontend-$BUILD_NUMBER"
                        docker push "$DOCKERHUB_REPO:frontend-latest"

                        echo "All seven application images pushed successfully."
                    '''
                }
            }
        }
    }

    post {
        always {
            // Publish Maven unit test results
            junit allowEmptyResults: true,
                  testResults: '**/target/surefire-reports/TEST-*.xml'

            // Publish Selenium functional test results
            junit allowEmptyResults: true,
                  testResults: 'test-results/functional-results.xml'

            // Archive HTML report and failure screenshots
            archiveArtifacts(
                artifacts: 'test-results/**',
                allowEmptyArchive: true,
                fingerprint: true
            )
        }

        success {
            echo 'ShopNexa build, tests, Docker image creation and push completed successfully!'
        }

        failure {
            echo 'ShopNexa pipeline failed. Check the console output.'
        }
    }
}

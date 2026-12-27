
pipeline {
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

                sh '''
                    echo "Repository checked out successfully."
                    echo "Branch: $BRANCH_NAME"
                    echo "Build: $BUILD_NUMBER"
                '''
            }
        }

        // Stage 2: Build all Maven services
        stage('Build') {
            agent {
                docker {
                    image 'maven:3.9.12-eclipse-temurin-21'
                    args '-u 104:109 -v /tmp/shopnexa-m2:/tmp/shopnexa-m2'
                    reuseNode true
                }
            }

            steps {
                sh '''
                    mvn -B -DskipTests clean package
                '''
            }
        }

        // Stage 3: Run backend unit tests
        stage('Unit Tests') {
            agent {
                docker {
                    image 'maven:3.9.12-eclipse-temurin-21'
                    args '-u 104:109 -v /tmp/shopnexa-m2:/tmp/shopnexa-m2'
                    reuseNode true
                }
            }

            steps {
                sh '''
                    mvn -B test
                '''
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

                    echo "Preparing test result directories..."
                    mkdir -p test-results/screenshots

                    echo "Starting Selenium Chrome container..."

                    docker rm -f shopnexa-selenium >/dev/null 2>&1 || true

                    docker run -d \
                        --name shopnexa-selenium \
                        --network host \
                        --shm-size=2g \
                        selenium/standalone-chrome:latest

                    echo "Waiting for Selenium to become ready..."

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
    raise SystemExit("Selenium did not become ready within 120 seconds.")
PY

                    echo "Creating Python virtual environment..."

                    python3 -m venv /tmp/shopnexa-functional-venv

                    . /tmp/shopnexa-functional-venv/bin/activate

                    echo "Installing functional testing dependencies..."

                    pip install -r tests/functional/requirements.txt

                    echo "Running Selenium functional tests..."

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

        // Stage 5: Build and push Docker images
        stage('Docker Image Creation and Push') {

            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_PASSWORD'
                    )
                ]) {

                    sh '''
                        set -eu

                        echo "$DOCKERHUB_PASSWORD" | docker login \
                            -u "$DOCKERHUB_USERNAME" \
                            --password-stdin

                        trap 'docker logout >/dev/null 2>&1 || true' EXIT

                        build_and_push_backend() {
                            SERVICE="$1"
                            DOCKERFILE="$2"

                            echo "Building $SERVICE..."

                            docker build \
                                -f "docker/Dockerfiles/$DOCKERFILE.Dockerfile" \
                                -t "$DOCKERHUB_REPO:$SERVICE-$BUILD_NUMBER" \
                                -t "$DOCKERHUB_REPO:$SERVICE-latest" \
                                .

                            echo "Pushing $SERVICE images..."

                            docker push "$DOCKERHUB_REPO:$SERVICE-$BUILD_NUMBER"
                            docker push "$DOCKERHUB_REPO:$SERVICE-latest"
                        }

                        build_and_push_backend auth-service auth-service
                        build_and_push_backend product-service product-service
                        build_and_push_backend order-service order-service
                        build_and_push_backend payment-service payment-service
                        build_and_push_backend notification-service notification-service
                        build_and_push_backend api-gateway api-gateway

                        echo "Building frontend..."

                        docker build \
                            -f frontend/Dockerfile \
                            -t "$DOCKERHUB_REPO:frontend-$BUILD_NUMBER" \
                            -t "$DOCKERHUB_REPO:frontend-latest" \
                            .

                        echo "Pushing frontend images..."

                        docker push "$DOCKERHUB_REPO:frontend-$BUILD_NUMBER"
                        docker push "$DOCKERHUB_REPO:frontend-latest"

                        echo "All seven application images built and pushed successfully."
                    '''
                }
            }
        }
    }

    // Reports and final pipeline status
    post {

        always {
            echo 'Publishing test results...'

            junit(
                allowEmptyResults: true,
                testResults: '**/target/surefire-reports/TEST-*.xml'
            )

            junit(
                allowEmptyResults: true,
                testResults: 'test-results/functional-results.xml'
            )

            archiveArtifacts(
                artifacts: 'test-results/**',
                allowEmptyArchive: true,
                fingerprint: true
            )
        }

        success {
            echo 'ShopNexa CI/CD pipeline completed successfully.'
        }

        failure {
            echo 'ShopNexa CI/CD pipeline failed. Check the failed stage and test reports.'
        }
    }
}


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

        // Stage 4: Build, tag and push application images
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
            junit allowEmptyResults: true,
                  testResults: '**/target/surefire-reports/TEST-*.xml'
        }

        success {
            echo 'ShopNexa build, tests, Docker image creation and push completed successfully!'
        }

        failure {
            echo 'ShopNexa pipeline failed. Check the console output.'
        }
    }
}

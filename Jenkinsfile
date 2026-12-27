
pipeline {
    // Use Maven and Java 21 inside a Docker container
    agent {
        docker {
            image 'maven:3.9.12-eclipse-temurin-21'
            args '-u 104:109 -v /tmp/shopnexa-m2:/tmp/shopnexa-m2'
        }
    }

    environment {
        MAVEN_OPTS = '-Dmaven.repo.local=/tmp/shopnexa-m2'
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
                echo 'ShopNexa source code checked out successfully.'
            }
        }

        // Stage 2: Build all Maven modules using Docker
        stage('Build') {
            steps {
                sh 'java -version'
                sh 'mvn -version'
                sh 'mvn -B -DskipTests clean package'
            }
        }

        // Stage 3: Execute unit tests
        stage('Unit Tests') {
            steps {
                sh 'mvn -B test'
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true,
                  testResults: '**/target/surefire-reports/TEST-*.xml'
        }

        success {
            echo 'ShopNexa Docker build and tests completed successfully!'
        }

        failure {
            echo 'ShopNexa pipeline failed. Check the console output.'
        }
    }
}

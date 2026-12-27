
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
    }

    stages {

        // Stage 1: Get source code from your GitHub repository
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // Stage 2: Build all Maven modules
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
            echo 'ShopNexa build and tests completed successfully!'
        }

        failure {
            echo 'ShopNexa pipeline failed. Check the console output.'
        }
    }
}

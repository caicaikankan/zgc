param(
  [string]$Tag = "zgc-app:latest",
  [int]$Port = 8501
)
docker build -t $Tag .
docker rm -f zgc-app 2>$null
docker run -d --name zgc-app -p "$Port`:8501" $Tag

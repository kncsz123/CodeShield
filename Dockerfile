FROM ubuntu:latest
LABEL authors="kncsz"

ENTRYPOINT ["top", "-b"]
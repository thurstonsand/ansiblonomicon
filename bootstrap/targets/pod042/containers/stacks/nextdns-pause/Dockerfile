FROM rust:1-slim AS builder

WORKDIR /build

COPY Cargo.toml Cargo.lock ./
COPY src ./src

RUN cargo build --release --locked \
    && strip /build/target/release/nextdns-pause

FROM gcr.io/distroless/cc-debian13

COPY --from=builder /build/target/release/nextdns-pause /usr/local/bin/nextdns-pause

EXPOSE 8080

ENTRYPOINT ["/usr/local/bin/nextdns-pause"]

# Dockerfile for Tuya Service
FROM node:18-alpine

WORKDIR /app

# Install dependencies
RUN npm init -y && \
    npm install express @tuya/tuya-connector-nodejs

# Copy server file
COPY . .

# Set environment variables
ENV TUYA_CONTEXT_URL=https://openapi-sg.iotbing.com
ENV TUYA_ACCESS_KEY=ppkfkcs9dc93r3hm59t5
ENV TUYA_SECRET_KEY=5aaaa5135d3b4a03ac65d0bbbdbbab65

EXPOSE 3000

CMD ["node", "server.js"]
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 100 },  // Ramp up to 100 users over 30s
    { duration: '1m', target: 100 },   // Stay at 100 users for 1m
    { duration: '30s', target: 500 },  // Ramp up to 500 users
    { duration: '1m', target: 500 },   // Stay at 500 users for 1m
    { duration: '30s', target: 1000 }, // Ramp up to 1000 users
    { duration: '1m', target: 1000 },  // Stay at 1000 users
    { duration: '1m', target: 0 },     // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests must complete below 500ms
    http_req_failed: ['rate<0.01'],   // Error rate must be less than 1%
  },
};

export default function () {
  // Simulate checking health endpoint
  let res = http.get('http://localhost:8000/health');
  check(res, {
    'status is 200': (r) => r.status === 200,
  });
  sleep(1);

  // Simulate an attendance API request (placeholder)
  let payload = JSON.stringify({
    camera_id: 'cam_01',
    timestamp: new Date().toISOString(),
    image_data: 'base64_encoded_string_placeholder'
  });

  let params = {
    headers: {
      'Content-Type': 'application/json',
    },
  };

  let recognizeRes = http.post('http://localhost:8000/api/v1/attendance/recognize', payload, params);
  check(recognizeRes, {
    'recognize status is 200 or 404': (r) => r.status === 200 || r.status === 404, // 404 if face not found
  });
  sleep(1);
}

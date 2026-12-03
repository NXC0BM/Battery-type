import { NestFactory } from '@nestjs/core';
import { ValidationPipe } from '@nestjs/common';
import session = require('express-session');
import { RedisStore } from 'connect-redis';
import { createClient } from 'redis';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import { AppModule } from './app.module';
import { NestExpressApplication } from '@nestjs/platform-express';
import { appendFileSync } from 'fs';
import { join } from 'path';

async function bootstrap() {
  const app = await NestFactory.create<NestExpressApplication>(AppModule);
  app.useStaticAssets(join(process.cwd(), 'public'));

  if (process.env.BATTERY_TYPE_NETWORK_LOG) app.use((req, res, next) => {
    if (req.path.startsWith('/api/battery_type')) res.once('finish', () => appendFileSync(process.env.BATTERY_TYPE_NETWORK_LOG!, JSON.stringify({at:new Date().toISOString(),method:req.method,path:req.path,remoteAddress:req.socket.remoteAddress,remotePort:req.socket.remotePort,localPort:req.socket.localPort,userAgent:req.headers['user-agent'],status:res.statusCode})+'\n'));
    next();
  });
  app.setGlobalPrefix('api');
  app.enableCors({origin: (process.env.BATTERY_TYPE_FRONTEND_ORIGINS || 'https://localhost:5401,https://127.0.0.1:5401,http://localhost:5401,http://127.0.0.1:5401,tauri://localhost,http://tauri.localhost,https://tauri.localhost').split(','),credentials:true});
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
    }),
  );

  const redisClient = createClient({ url: process.env.REDIS_URL || 'redis://localhost:6379' });
  await redisClient.connect();

  app.use(
    session({
      store: new RedisStore({ client: redisClient }),
      secret: process.env.SESSION_SECRET || 'battery-type-local-development-only',
      resave: false,
      saveUninitialized: false,
      cookie: { maxAge: 1000 * 60 * 60 * 24 },
    }),
  );

  const config = new DocumentBuilder()
    .setTitle('Battery Runtime API')
    .setVersion('1.0')
    .addCookieAuth('connect.sid')
    .build();
  const document = SwaggerModule.createDocument(app, config);
  SwaggerModule.setup('api/docs', app, document);

  await app.listen(Number(process.env.PORT || 5400), '0.0.0.0');
  console.log(`battery_type API: http://127.0.0.1:${process.env.PORT || 5400}/api/docs`);
}
bootstrap();

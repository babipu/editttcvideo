import React from 'react';
import {Composition} from 'remotion';
import {Film, FPS, TOTAL} from './Film';
export const RemotionRoot: React.FC = () => (
  <Composition id="Overlay" component={Film} durationInFrames={TOTAL * FPS} fps={FPS} width={1920} height={1080} />
);

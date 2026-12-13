import React from 'react';
import {Composition, Still} from 'remotion';
import {Thumb} from './Thumb';
import {ThumbGraphic} from './ThumbGraphic';
import {Reel, TOTAL} from './Reel';
export const Root: React.FC = () => (
  <>
  <Composition id="Reel" component={Reel} durationInFrames={Math.round(TOTAL * 30)} fps={30} width={1080} height={1920} />
  <Still id="Thumb" component={Thumb} width={1080} height={1920} />
  <Still id="ThumbGraphic" component={ThumbGraphic} width={1080} height={1920} />
  </>
);

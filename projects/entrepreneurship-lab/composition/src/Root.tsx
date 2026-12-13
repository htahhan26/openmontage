import React from 'react';
import {Composition, Still} from 'remotion';
import {Thumb} from './Thumb';
import {ThumbGraphic} from './ThumbGraphic';
import {Reel, TOTAL} from './Reel';
import {Story, STORY_DUR} from './Story';
export const Root: React.FC = () => (
  <>
  <Composition id="Reel" component={Reel} durationInFrames={Math.round(TOTAL * 30)} fps={30} width={1080} height={1920} />
  <Still id="Thumb" component={Thumb} width={1080} height={1920} />
  <Still id="ThumbGraphic" component={ThumbGraphic} width={1080} height={1920} />
  <Composition id="Story" component={Story} durationInFrames={STORY_DUR * 30} fps={30} width={1080} height={1920} defaultProps={{still: false}} />
  <Still id="StoryStill" component={Story} width={1080} height={1920} defaultProps={{still: true}} />
  </>
);

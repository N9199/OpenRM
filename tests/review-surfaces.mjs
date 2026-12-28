import assert from 'node:assert/strict';
import {reviewSurfaces} from '../experiments/field/review-surfaces.mjs';
const flight={scale:{status:'withheld'},metric:{trial:{rise:1.8,run:3}},
  span:[0,100],rows:[[10],[20],[30]],screens:[]};
const input={schema:'openrm.constrained.1',tracks:[],links:[],views:[{flight,structure:[]}]};
const [g]=reviewSurfaces(input);
assert.equal(g.units,'unit rise');
assert(g.parts.every(p=>p.scale==='withheld'));
assert.equal(flight.metric.trial.rise,1.8);
flight.scale.status='conditional';
assert.equal(reviewSurfaces(input)[0].units,'conditional metres');
assert.equal(reviewSurfaces(input)[0].mapEligible,false);

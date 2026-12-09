import {Img, staticFile} from 'remotion';
import {apexYAt} from './camera';
import {registration, ShotSlot} from './data';

// The registered scale and position hold across each cut.
export const Shot: React.FC<{slot: ShotSlot; frame: number}> = ({slot, frame}) => {
  const reg = registration[slot.id];
  const apexY = apexYAt(frame);
  if (!reg) {
    return (
      <div style={{position: 'absolute', top: '70%', width: '100%', textAlign: 'center', color: '#bbb', font: '24px system-ui'}}>
        Awaiting registered still: {slot.id}
      </div>
    );
  }
  const s = reg.scale;
  const left = reg.apexX - reg.apex[0] * s;
  const top = apexY - reg.apex[1] * s;
  return (
    <Img
      src={staticFile(reg.src)}
      style={{
        position: 'absolute',
        left: 0,
        top: 0,
        width: reg.w,
        height: reg.h,
        transformOrigin: '0 0',
        transform: `translate(${left}px, ${top}px) scale(${s})`,
      }}
    />
  );
};

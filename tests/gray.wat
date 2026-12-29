(module (memory (export "memory") 6)
(func (export "gray") (param $bytes i32)
(local $i i32) (local $v v128)
(loop $again
(local.set $v (v128.load (local.get $i)))
(v128.store (i32.add (local.get $i) (local.get $bytes))
 (i32x4.shr_u
 (i32x4.add
  (i32x4.add (v128.and (local.get $v) (i32x4.splat (i32.const 255)))
             (v128.and (i32x4.shr_u (local.get $v) (i32.const 16)) (i32x4.splat (i32.const 255))))
  (v128.and (i32x4.shr_u (local.get $v) (i32.const 7)) (i32x4.splat (i32.const 510))))
 (i32.const 2)))
(local.set $i (i32.add (local.get $i) (i32.const 16)))
(br_if $again (i32.lt_u (local.get $i) (local.get $bytes))))))

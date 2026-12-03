#map = affine_map<()[s0] -> (s0)>
#map1 = affine_map<()[s0] -> (s0 + 2)>
#map2 = affine_map<()[s0] -> (s0 + 4)>
module {
  func.func @phase1(%arg0: memref<12x8xf32>, %arg1: memref<12x8xf32>) {
    %c1 = arith.constant 1 : index
    %c1_0 = arith.constant 1 : index
    air.launch (%arg2, %arg3) in (%arg4=%c1, %arg5=%c1_0) args(%arg6=%arg0, %arg7=%arg1) : memref<12x8xf32>, memref<12x8xf32> {
      air.segment @seg_0_0  args(%arg8=%arg6, %arg9=%arg7) : memref<12x8xf32>, memref<12x8xf32> {
        %alloc = memref.alloc() : memref<6x4xf32, 1 : i32>
        %alloc_1 = memref.alloc() : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%alloc[] [] [], %arg8[0, 0] [6, 4] [8, 1]) : (memref<6x4xf32, 1 : i32>, memref<12x8xf32>)
        %c2 = arith.constant 2 : index
        %c2_2 = arith.constant 2 : index
        air.herd @herd_s0_h0  tile (%arg10, %arg11) in (%arg12=%c2, %arg13=%c2_2) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_3 = arith.constant 2 : index
        %c2_4 = arith.constant 2 : index
        air.herd @herd_s0_h1  tile (%arg10, %arg11) in (%arg12=%c2_3, %arg13=%c2_4) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_5 = arith.constant 2 : index
        %c2_6 = arith.constant 2 : index
        air.herd @herd_s0_h2  tile (%arg10, %arg11) in (%arg12=%c2_5, %arg13=%c2_6) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_7 = arith.constant 2 : index
        %c2_8 = arith.constant 2 : index
        air.herd @herd_s0_h3  tile (%arg10, %arg11) in (%arg12=%c2_7, %arg13=%c2_8) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_9 = arith.constant 2 : index
        %c2_10 = arith.constant 2 : index
        air.herd @herd_s0_h4  tile (%arg10, %arg11) in (%arg12=%c2_9, %arg13=%c2_10) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_11 = arith.constant 2 : index
        %c2_12 = arith.constant 2 : index
        air.herd @herd_s0_h5  tile (%arg10, %arg11) in (%arg12=%c2_11, %arg13=%c2_12) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        memref.dealloc %alloc : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%arg9[0, 0] [6, 4] [8, 1], %alloc_1[] [] []) : (memref<12x8xf32>, memref<6x4xf32, 1 : i32>)
        memref.dealloc %alloc_1 : memref<6x4xf32, 1 : i32>
      }
      air.segment @seg_0_1  args(%arg8=%arg6, %arg9=%arg7) : memref<12x8xf32>, memref<12x8xf32> {
        %alloc = memref.alloc() : memref<6x4xf32, 1 : i32>
        %alloc_1 = memref.alloc() : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%alloc[] [] [], %arg8[0, 4] [6, 4] [8, 1]) : (memref<6x4xf32, 1 : i32>, memref<12x8xf32>)
        %c2 = arith.constant 2 : index
        %c2_2 = arith.constant 2 : index
        air.herd @herd_s1_h0  tile (%arg10, %arg11) in (%arg12=%c2, %arg13=%c2_2) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_3 = arith.constant 2 : index
        %c2_4 = arith.constant 2 : index
        air.herd @herd_s1_h1  tile (%arg10, %arg11) in (%arg12=%c2_3, %arg13=%c2_4) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_5 = arith.constant 2 : index
        %c2_6 = arith.constant 2 : index
        air.herd @herd_s1_h2  tile (%arg10, %arg11) in (%arg12=%c2_5, %arg13=%c2_6) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_7 = arith.constant 2 : index
        %c2_8 = arith.constant 2 : index
        air.herd @herd_s1_h3  tile (%arg10, %arg11) in (%arg12=%c2_7, %arg13=%c2_8) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_9 = arith.constant 2 : index
        %c2_10 = arith.constant 2 : index
        air.herd @herd_s1_h4  tile (%arg10, %arg11) in (%arg12=%c2_9, %arg13=%c2_10) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_11 = arith.constant 2 : index
        %c2_12 = arith.constant 2 : index
        air.herd @herd_s1_h5  tile (%arg10, %arg11) in (%arg12=%c2_11, %arg13=%c2_12) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        memref.dealloc %alloc : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%arg9[0, 4] [6, 4] [8, 1], %alloc_1[] [] []) : (memref<12x8xf32>, memref<6x4xf32, 1 : i32>)
        memref.dealloc %alloc_1 : memref<6x4xf32, 1 : i32>
      }
      air.segment @seg_1_0  args(%arg8=%arg6, %arg9=%arg7) : memref<12x8xf32>, memref<12x8xf32> {
        %alloc = memref.alloc() : memref<6x4xf32, 1 : i32>
        %alloc_1 = memref.alloc() : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%alloc[] [] [], %arg8[6, 0] [6, 4] [8, 1]) : (memref<6x4xf32, 1 : i32>, memref<12x8xf32>)
        %c2 = arith.constant 2 : index
        %c2_2 = arith.constant 2 : index
        air.herd @herd_s2_h0  tile (%arg10, %arg11) in (%arg12=%c2, %arg13=%c2_2) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_3 = arith.constant 2 : index
        %c2_4 = arith.constant 2 : index
        air.herd @herd_s2_h1  tile (%arg10, %arg11) in (%arg12=%c2_3, %arg13=%c2_4) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_5 = arith.constant 2 : index
        %c2_6 = arith.constant 2 : index
        air.herd @herd_s2_h2  tile (%arg10, %arg11) in (%arg12=%c2_5, %arg13=%c2_6) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_7 = arith.constant 2 : index
        %c2_8 = arith.constant 2 : index
        air.herd @herd_s2_h3  tile (%arg10, %arg11) in (%arg12=%c2_7, %arg13=%c2_8) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_9 = arith.constant 2 : index
        %c2_10 = arith.constant 2 : index
        air.herd @herd_s2_h4  tile (%arg10, %arg11) in (%arg12=%c2_9, %arg13=%c2_10) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_11 = arith.constant 2 : index
        %c2_12 = arith.constant 2 : index
        air.herd @herd_s2_h5  tile (%arg10, %arg11) in (%arg12=%c2_11, %arg13=%c2_12) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        memref.dealloc %alloc : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%arg9[6, 0] [6, 4] [8, 1], %alloc_1[] [] []) : (memref<12x8xf32>, memref<6x4xf32, 1 : i32>)
        memref.dealloc %alloc_1 : memref<6x4xf32, 1 : i32>
      }
      air.segment @seg_1_1  args(%arg8=%arg6, %arg9=%arg7) : memref<12x8xf32>, memref<12x8xf32> {
        %alloc = memref.alloc() : memref<6x4xf32, 1 : i32>
        %alloc_1 = memref.alloc() : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%alloc[] [] [], %arg8[6, 4] [6, 4] [8, 1]) : (memref<6x4xf32, 1 : i32>, memref<12x8xf32>)
        %c2 = arith.constant 2 : index
        %c2_2 = arith.constant 2 : index
        air.herd @herd_s3_h0  tile (%arg10, %arg11) in (%arg12=%c2, %arg13=%c2_2) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_3 = arith.constant 2 : index
        %c2_4 = arith.constant 2 : index
        air.herd @herd_s3_h1  tile (%arg10, %arg11) in (%arg12=%c2_3, %arg13=%c2_4) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_5 = arith.constant 2 : index
        %c2_6 = arith.constant 2 : index
        air.herd @herd_s3_h2  tile (%arg10, %arg11) in (%arg12=%c2_5, %arg13=%c2_6) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_7 = arith.constant 2 : index
        %c2_8 = arith.constant 2 : index
        air.herd @herd_s3_h3  tile (%arg10, %arg11) in (%arg12=%c2_7, %arg13=%c2_8) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map1()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map1()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_9 = arith.constant 2 : index
        %c2_10 = arith.constant 2 : index
        air.herd @herd_s3_h4  tile (%arg10, %arg11) in (%arg12=%c2_9, %arg13=%c2_10) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        %c2_11 = arith.constant 2 : index
        %c2_12 = arith.constant 2 : index
        air.herd @herd_s3_h5  tile (%arg10, %arg11) in (%arg12=%c2_11, %arg13=%c2_12) args(%arg14=%alloc, %arg15=%alloc_1) : memref<6x4xf32, 1 : i32>, memref<6x4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 1.000000e+00 : f32
          %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>
          %0 = affine.apply #map2()[%arg10]
          %1 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)
          affine.for %arg16 = 0 to 1 {
            affine.for %arg17 = 0 to 1 {
              %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
              %5 = arith.addf %4, %4 : f32
              %6 = arith.addf %5, %cst : f32
              affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>
            }
          }
          memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>
          %2 = affine.apply #map2()[%arg10]
          %3 = affine.apply #map1()[%arg11]
          air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)
          memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>
        }
        memref.dealloc %alloc : memref<6x4xf32, 1 : i32>
        air.dma_memcpy_nd (%arg9[6, 4] [6, 4] [8, 1], %alloc_1[] [] []) : (memref<12x8xf32>, memref<6x4xf32, 1 : i32>)
        memref.dealloc %alloc_1 : memref<6x4xf32, 1 : i32>
      }
    }
    return
  }
}

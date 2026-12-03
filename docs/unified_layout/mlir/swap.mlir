module {
  func.func @spatial(%arg0: memref<4xf32>) {
    %c1 = arith.constant 1 : index
    %c1_0 = arith.constant 1 : index
    air.launch (%arg1, %arg2) in (%arg3=%c1, %arg4=%c1_0) args(%arg5=%arg0) : memref<4xf32> {
      air.segment @seg_0_0  args(%arg6=%arg5) : memref<4xf32> {
        %alloc = memref.alloc() : memref<4xf32, 1 : i32>
        %c2 = arith.constant 2 : index
        %c2_1 = arith.constant 2 : index
        air.herd @herd_s0_h0  tile (%arg7, %arg8) in (%arg9=%c2, %arg10=%c2_1) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_2 = arith.constant 2 : index
        %c2_3 = arith.constant 2 : index
        air.herd @herd_s0_h1  tile (%arg7, %arg8) in (%arg9=%c2_2, %arg10=%c2_3) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_4 = arith.constant 2 : index
        %c2_5 = arith.constant 2 : index
        air.herd @herd_s0_h2  tile (%arg7, %arg8) in (%arg9=%c2_4, %arg10=%c2_5) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_6 = arith.constant 2 : index
        %c2_7 = arith.constant 2 : index
        air.herd @herd_s0_h3  tile (%arg7, %arg8) in (%arg9=%c2_6, %arg10=%c2_7) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_8 = arith.constant 2 : index
        %c2_9 = arith.constant 2 : index
        air.herd @herd_s0_h4  tile (%arg7, %arg8) in (%arg9=%c2_8, %arg10=%c2_9) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_10 = arith.constant 2 : index
        %c2_11 = arith.constant 2 : index
        air.herd @herd_s0_h5  tile (%arg7, %arg8) in (%arg9=%c2_10, %arg10=%c2_11) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        air.dma_memcpy_nd (%arg6[] [] [], %alloc[] [] []) : (memref<4xf32>, memref<4xf32, 1 : i32>)
        memref.dealloc %alloc : memref<4xf32, 1 : i32>
      }
      air.segment @seg_0_1  args(%arg6=%arg5) : memref<4xf32> {
        %alloc = memref.alloc() : memref<4xf32, 1 : i32>
        %c2 = arith.constant 2 : index
        %c2_1 = arith.constant 2 : index
        air.herd @herd_s1_h0  tile (%arg7, %arg8) in (%arg9=%c2, %arg10=%c2_1) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_2 = arith.constant 2 : index
        %c2_3 = arith.constant 2 : index
        air.herd @herd_s1_h1  tile (%arg7, %arg8) in (%arg9=%c2_2, %arg10=%c2_3) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 6 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_4 = arith.constant 2 : index
        %c2_5 = arith.constant 2 : index
        air.herd @herd_s1_h2  tile (%arg7, %arg8) in (%arg9=%c2_4, %arg10=%c2_5) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_6 = arith.constant 2 : index
        %c2_7 = arith.constant 2 : index
        air.herd @herd_s1_h3  tile (%arg7, %arg8) in (%arg9=%c2_6, %arg10=%c2_7) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 8 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_8 = arith.constant 2 : index
        %c2_9 = arith.constant 2 : index
        air.herd @herd_s1_h4  tile (%arg7, %arg8) in (%arg9=%c2_8, %arg10=%c2_9) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_10 = arith.constant 2 : index
        %c2_11 = arith.constant 2 : index
        air.herd @herd_s1_h5  tile (%arg7, %arg8) in (%arg9=%c2_10, %arg10=%c2_11) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 10 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        air.dma_memcpy_nd (%arg6[] [] [], %alloc[] [] []) : (memref<4xf32>, memref<4xf32, 1 : i32>)
        memref.dealloc %alloc : memref<4xf32, 1 : i32>
      }
      air.segment @seg_1_0  args(%arg6=%arg5) : memref<4xf32> {
        %alloc = memref.alloc() : memref<4xf32, 1 : i32>
        %c2 = arith.constant 2 : index
        %c2_1 = arith.constant 2 : index
        air.herd @herd_s2_h0  tile (%arg7, %arg8) in (%arg9=%c2, %arg10=%c2_1) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_2 = arith.constant 2 : index
        %c2_3 = arith.constant 2 : index
        air.herd @herd_s2_h1  tile (%arg7, %arg8) in (%arg9=%c2_2, %arg10=%c2_3) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_4 = arith.constant 2 : index
        %c2_5 = arith.constant 2 : index
        air.herd @herd_s2_h2  tile (%arg7, %arg8) in (%arg9=%c2_4, %arg10=%c2_5) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_6 = arith.constant 2 : index
        %c2_7 = arith.constant 2 : index
        air.herd @herd_s2_h3  tile (%arg7, %arg8) in (%arg9=%c2_6, %arg10=%c2_7) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_8 = arith.constant 2 : index
        %c2_9 = arith.constant 2 : index
        air.herd @herd_s2_h4  tile (%arg7, %arg8) in (%arg9=%c2_8, %arg10=%c2_9) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 0 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_10 = arith.constant 2 : index
        %c2_11 = arith.constant 2 : index
        air.herd @herd_s2_h5  tile (%arg7, %arg8) in (%arg9=%c2_10, %arg10=%c2_11) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 2 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        air.dma_memcpy_nd (%arg6[] [] [], %alloc[] [] []) : (memref<4xf32>, memref<4xf32, 1 : i32>)
        memref.dealloc %alloc : memref<4xf32, 1 : i32>
      }
      air.segment @seg_1_1  args(%arg6=%arg5) : memref<4xf32> {
        %alloc = memref.alloc() : memref<4xf32, 1 : i32>
        %c2 = arith.constant 2 : index
        %c2_1 = arith.constant 2 : index
        air.herd @herd_s3_h0  tile (%arg7, %arg8) in (%arg9=%c2, %arg10=%c2_1) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_2 = arith.constant 2 : index
        %c2_3 = arith.constant 2 : index
        air.herd @herd_s3_h1  tile (%arg7, %arg8) in (%arg9=%c2_2, %arg10=%c2_3) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 0 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_4 = arith.constant 2 : index
        %c2_5 = arith.constant 2 : index
        air.herd @herd_s3_h2  tile (%arg7, %arg8) in (%arg9=%c2_4, %arg10=%c2_5) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_6 = arith.constant 2 : index
        %c2_7 = arith.constant 2 : index
        air.herd @herd_s3_h3  tile (%arg7, %arg8) in (%arg9=%c2_6, %arg10=%c2_7) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 2 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_8 = arith.constant 2 : index
        %c2_9 = arith.constant 2 : index
        air.herd @herd_s3_h4  tile (%arg7, %arg8) in (%arg9=%c2_8, %arg10=%c2_9) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 4 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        %c2_10 = arith.constant 2 : index
        %c2_11 = arith.constant 2 : index
        air.herd @herd_s3_h5  tile (%arg7, %arg8) in (%arg9=%c2_10, %arg10=%c2_11) args(%arg11=%alloc) : memref<4xf32, 1 : i32> attributes {x_loc = 4 : i64, y_loc = 6 : i64} {
          %cst = arith.constant 0.000000e+00 : f32
          %alloc_12 = memref.alloc() : memref<4xf32, 2 : i32>
          affine.for %arg12 = 0 to 4 {
            affine.store %cst, %alloc_12[%arg12] : memref<4xf32, 2 : i32>
          }
          air.dma_memcpy_nd (%arg11[] [] [], %alloc_12[] [] []) : (memref<4xf32, 1 : i32>, memref<4xf32, 2 : i32>)
          memref.dealloc %alloc_12 : memref<4xf32, 2 : i32>
        }
        air.dma_memcpy_nd (%arg6[] [] [], %alloc[] [] []) : (memref<4xf32>, memref<4xf32, 1 : i32>)
        memref.dealloc %alloc : memref<4xf32, 1 : i32>
      }
    }
    return
  }
}

